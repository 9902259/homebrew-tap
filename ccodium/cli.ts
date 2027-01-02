#!/usr/bin/env bun
import {
  lstatSync,
  realpathSync,
  readFileSync,
  writeFileSync,
  renameSync,
  unlinkSync,
} from "node:fs";
import { dirname, relative, resolve } from "node:path";
import { randomUUID } from "node:crypto";
import { createInterface } from "node:readline/promises";
import { version } from "../package.json";

const providers = {
  anthropic: ["https://api.anthropic.com/v1", "messages", "ANTHROPIC_API_KEY"],
  responses: ["https://api.openai.com/v1", "responses", "OPENAI_API_KEY"],
  chat: ["https://api.openai.com/v1", "chat/completions", "OPENAI_API_KEY"],
};
type Provider = keyof typeof providers;
const help = `CCodium ${version}
ccodium [--api anthropic|responses|chat] [--model MODEL] [--base-url URL] [prompt]
Omit the prompt for interactive mode with approved file reads and writes.
Set CCODIUM_MODEL and ANTHROPIC_API_KEY (default) or OPENAI_API_KEY.
Custom endpoints use CCODIUM_API_KEY. Include /v1 in the base URL.`;

const instructions =
  "You are CCodium, a coding assistant. Only claim edits after a successful tool result. Use relative paths. Read existing files before replacing them.";
const tools = [
  {
    name: "read_file",
    description: "Read a UTF-8 file in the working directory",
    parameters: {
      type: "object",
      properties: { path: { type: "string" } },
      required: ["path"],
      additionalProperties: false,
    },
  },
  {
    name: "write_file",
    description: "Create or replace a UTF-8 file with its full content",
    parameters: {
      type: "object",
      properties: { path: { type: "string" }, content: { type: "string" } },
      required: ["path", "content"],
      additionalProperties: false,
    },
  },
];
const terminal =
  process.stdin.isTTY && process.stdout.isTTY
    ? createInterface({ input: process.stdin, output: process.stdout })
    : undefined;
const visible = (s: string) =>
  s.replace(/[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/g, "�");
const snapshots = new Map<string, string>();
const root = realpathSync(".");
const limit = 100_000;

function inspect(path: string) {
  const rel = relative(root, path);
  if (
    !rel ||
    rel === ".." ||
    rel.startsWith("../") ||
    realpathSync(dirname(path)) !== dirname(path)
  )
    throw Error("Use a file inside the working directory without symlinks");
  const stat = lstatSync(path, { throwIfNoEntry: false });
  if (stat && (!stat.isFile() || stat.size > limit))
    throw Error("Expected a regular file up to 100 KB");
  return stat;
}

async function fileTool(
  name: string,
  args: { path: string; content?: string },
) {
  if (!process.stdin.isTTY || !process.stdout.isTTY)
    throw Error("Interactive terminal required");
  if (
    typeof args.path !== "string" ||
    visible(args.path) !== args.path ||
    args.path.includes("\n")
  )
    throw Error("Invalid path");
  const path = resolve(root, args.path);
  const stat = inspect(path);
  if (name === "read_file") {
    if (!stat) throw Error("File does not exist");
    if ((await terminal!.question(`Send ${path} to the model? [y/N] `)) !== "y")
      return "Denied";
    inspect(path);
    const text = new TextDecoder("utf-8", {
      fatal: true,
      ignoreBOM: true,
    }).decode(readFileSync(path));
    snapshots.set(path, text);
    return text;
  }
  if (
    name !== "write_file" ||
    typeof args.content !== "string" ||
    Buffer.byteLength(args.content) > limit
  )
    throw Error("Invalid tool or content");
  if (stat && !snapshots.has(path)) throw Error("Read the file before editing");
  console.log(visible(args.content));
  if (
    (await terminal!.question(
      `Write the full content above to ${path}? [y/N] `,
    )) !== "y"
  )
    return "Denied";
  const current = inspect(path);
  if (!stat) {
    writeFileSync(path, args.content, { flag: "wx", mode: 0o600 });
  } else {
    if (!current || readFileSync(path, "utf8") !== snapshots.get(path))
      throw Error("File changed. Read again.");
    const temp = path + "." + randomUUID();
    try {
      writeFileSync(temp, args.content, {
        flag: "wx",
        mode: current.mode & 0o777,
      });
      renameSync(temp, path);
    } finally {
      if (lstatSync(temp, { throwIfNoEntry: false })) unlinkSync(temp);
    }
  }
  snapshots.set(path, args.content);
  return "Saved";
}

function options() {
  const args = process.argv.slice(2);
  const values = new Map<string, string>();
  while (args[0]?.startsWith("-")) {
    const flag = args.shift()!;
    if (flag === "--") break;
    if (flag === "--help" || flag === "-h") return console.log(help);
    if (flag === "--version") return console.log(version);
    if (!["--api", "--base-url", "--model"].includes(flag) || !args[0])
      throw Error(help);
    values.set(flag, args.shift()!);
  }
  const api = (values.get("--api") ??
    process.env.CCODIUM_API ??
    "anthropic") as Provider;
  if (!Object.hasOwn(providers, api)) throw Error(help);
  const [base, route, credential] = providers[api];
  const custom = values.get("--base-url") ?? process.env.CCODIUM_BASE_URL;
  const url = new URL(custom ?? base);
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if (
    url.search ||
    url.hash ||
    url.username ||
    url.password ||
    !(url.protocol === "https:" || (local && url.protocol === "http:"))
  )
    throw Error("Invalid base URL");
  url.pathname = url.pathname.replace(/\/+$/, "") + "/" + route;
  const keyName = custom ? "CCODIUM_API_KEY" : credential;
  const key = process.env[keyName];
  if (!key && !local) throw Error("Set " + keyName);
  const model = values.get("--model") ?? process.env.CCODIUM_MODEL;
  if (!model) throw Error("Specify --model or CCODIUM_MODEL");
  return { api, model, url, key, prompt: args.join(" ") };
}

async function main() {
  const config = options();
  if (!config) return;
  const { api, model, url, key, prompt } = config;
  const interactive = !prompt && process.stdin.isTTY && process.stdout.isTTY;
  const headers = new Headers({ "content-type": "application/json" });
  if (api === "anthropic") {
    headers.set("anthropic-version", "2023-06-01");
    if (key) headers.set("x-api-key", key);
  } else if (key) headers.set("authorization", "Bearer " + key);
  const definitions = interactive
    ? tools.map((tool) => {
        if (api === "anthropic")
          return {
            name: tool.name,
            description: tool.description,
            input_schema: tool.parameters,
          };
        if (api === "chat") return { type: "function", function: tool };
        return { type: "function", ...tool };
      })
    : undefined;
  const history: any[] = [];
  if (api === "chat") history.push({ role: "system", content: instructions });
  if (interactive)
    console.log(`CCodium · ${model} · ${url.host} · /exit to quit`);
  do {
    const input = interactive
      ? await terminal!.question("> ")
      : prompt || (await Bun.stdin.text());
    if (!interactive && !input.trim()) throw Error(help);
    if (input === "/exit" && interactive) return;
    if (!input.trim()) continue;
    history.push({ role: "user", content: input });
    for (let round = 0; ; round++) {
      if (round === 12) throw Error("Tool round limit reached");
      const common = { model, tools: definitions };
      const body =
        api === "anthropic"
          ? {
              ...common,
              system: instructions,
              max_tokens: 8192,
              messages: history,
            }
          : api === "responses"
            ? { ...common, store: false, instructions, input: history }
            : { ...common, store: false, messages: history };
      const response = await fetch(url, {
        method: "POST",
        headers,
        body: JSON.stringify(body),
        redirect: "error",
        signal: AbortSignal.timeout(180000),
      });
      if (!response.ok)
        throw Error(
          `Provider returned HTTP ${response.status} from ${url.host}`,
        );
      const data = (await response.json()) as any;
      const calls: { id: string; name: string; args: any }[] = [];
      const text: string[] = [];
      if (api === "anthropic") {
        history.push({ role: "assistant", content: data.content });
        for (const part of data.content) {
          if (part.type === "text") text.push(part.text);
          if (part.type === "tool_use")
            calls.push({ id: part.id, name: part.name, args: part.input });
        }
      } else if (api === "responses") {
        for (const item of data.output) {
          if (item.type === "message") {
            const answer = item.content
              .map((part: any) => part.text ?? part.refusal)
              .join("\n");
            text.push(answer);
            history.push({ role: "assistant", content: answer });
          } else if (item.type === "function_call") {
            const { name, call_id } = item;
            history.push({
              type: item.type,
              name,
              call_id,
              arguments: item.arguments,
            });
            calls.push({ id: call_id, name, args: JSON.parse(item.arguments) });
          }
        }
      } else {
        const message = data.choices[0].message;
        history.push(message);
        if (message.content) text.push(message.content);
        for (const call of message.tool_calls ?? [])
          calls.push({
            id: call.id,
            name: call.function.name,
            args: JSON.parse(call.function.arguments),
          });
      }
      if (text.length) console.log(visible(text.join("\n")));
      if (!calls.length) {
        if (!text.length) throw Error("Empty provider response");
        break;
      }
      if (!interactive) throw Error("Unexpected tool call");
      const results = [];
      for (const call of calls) {
        let output: string;
        try {
          output = await fileTool(call.name, call.args);
        } catch (error) {
          output = error instanceof Error ? error.message : "Tool failed";
        }
        if (api === "anthropic")
          results.push({
            type: "tool_result",
            tool_use_id: call.id,
            content: output,
          });
        if (api === "responses")
          history.push({
            type: "function_call_output",
            call_id: call.id,
            output,
          });
        if (api === "chat")
          history.push({
            role: "tool",
            tool_call_id: call.id,
            content: output,
          });
      }
      if (results.length) history.push({ role: "user", content: results });
    }
  } while (interactive);
}
try {
  await main();
} catch (error) {
  console.error(
    visible(error instanceof Error ? error.message : "CCodium failed"),
  );
  process.exitCode = 1;
} finally {
  terminal?.close();
}
