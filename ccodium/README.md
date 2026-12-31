# CCodium

An independent terminal coding assistant for the latest stable Bun. Install or refresh from this tap's main branch with Bun.

```sh
bun install -g github:9902259/homebrew-tap#main
ccodium --help
```

Set CCODIUM_MODEL to a model ID from your provider and export the corresponding API key from your secret manager. CCodium uses API credentials. Claude subscription login is unavailable.

| CCODIUM_API or --api | Route | Credential |
|---|---|---|
| anthropic (default) | /v1/messages | ANTHROPIC_API_KEY |
| responses | /v1/responses | OPENAI_API_KEY |
| chat | /v1/chat/completions | OPENAI_API_KEY |

```sh
ccodium --api anthropic --model claude-sonnet-4-6
ccodium --api responses --model gpt-4.1 "Explain git rebase"
ccodium --api chat --model gpt-4.1 "Write a TypeScript parser"
ccodium --api chat --base-url http://127.0.0.1:8080/v1 --model local
```

Custom endpoints use CCODIUM_BASE_URL or --base-url including the API version, and a separate CCODIUM_API_KEY. HTTPS is required outside loopback. A local server can run without a key.

Start without a prompt in a terminal for interactive use. Name the files to work on. Review each request and type y to send a file to the model or save a proposed replacement. Files must be UTF-8, at most 100 KB, inside the current directory, with existing parent directories. Use a trusted working directory. Bun can load environment variables from local .env files. Type /exit to finish.

A prompt argument or piped input runs one request with file tools disabled. CCodium keeps history in memory. It sends prompts, conversation context and approved file contents to the selected endpoint. Provider retention policies apply. CCodium has no analytics, background reporting, update checks or runtime package dependencies.
