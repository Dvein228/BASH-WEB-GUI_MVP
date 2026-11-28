# Local Agent architecture


## Why a Local Agent is required

The current Streamlit app runs Python on the Streamlit host. Therefore, `subprocess.run()` in `executor.py` executes on that host, not on the visitor's computer. A browser page cannot directly launch arbitrary terminal commands on the visitor's machine.

The app must keep Streamlit as its web UI and move command execution to a separately installed process on the user's computer.

## Target architecture

```text
Browser
  |
  v
Streamlit Cloud app ---- authenticated request/result channel ----+
  |                                                               |
  | AI analysis                                                   v
  +---------------------------------------------------------- Relay service
                                                                  ^
                                                                  | outbound
                                                                  | authenticated
                                                                  | connection
                                                                  v
                                                            Local Agent
                                                                  |
                                                                  v
                                                        Allowlisted Linux tools
```

The relay is a separate, small service because Streamlit Community Cloud is not a reliable inbound endpoint for arbitrary connections from a visitor's computer. Both the Streamlit app and the Local Agent make outbound authenticated connections to the relay.

## Security requirements

- Never expose an unauthenticated local HTTP endpoint or a general-purpose remote shell.
- Never accept an arbitrary executable name, shell string, or unrestricted argument list from the web UI.
- The agent accepts only command IDs from the app's allowlist: initially `ls`, `cat`, and `grep`. `cd` is represented as a validated working-directory change, not a subprocess.
- Build argument arrays and call subprocess without `shell=True`.
- Validate paths and keep file access inside a user-selected working directory (including symlink resolution).
- Require an explicit user confirmation for each command request.
- Use short-lived pairing codes, per-device credentials, TLS, request IDs, expiry, and replay protection.
- Apply execution timeouts and output-size limits.
- Do not send API keys or relay credentials to the browser. Keep AI credentials in Streamlit secrets and device credentials local to the agent.
- The agent must show which command and path are about to be used and provide a way to disconnect it.

## Current repository assessment

- `app.py` currently calls `execute_command()` from the Streamlit process.
- `executor.py` uses `subprocess.run()` without `shell=True`, which is a good starting point, but the process runs on the Streamlit host when deployed.
- `cd` currently updates only `st.session_state.current_dir`; it does not run a shell command.
- `commands.py` already provides a small command/flag allowlist. This should remain the source of allowed UI choices, with independent validation inside the agent.
- `ai_functions.py` can remain largely unchanged: it should receive the result returned by the agent and explain it.
- `data/history.json` is currently stored beside the app. On a hosted deployment this is server-side and may not be persistent across restarts or shared safely across users. History should become per-user/session data or be stored in a proper database.

## Implementation phases

1. **Relay contract:** choose and deploy a small relay service. Define pairing, device authentication, command request, result, disconnect, and expiry messages.
2. **Local Agent:** implement the Linux agent with an independent allowlist, path restrictions, explicit confirmation, timeouts, output limits, and authenticated outbound relay connection.
3. **Streamlit integration:** replace the direct executor call with a client for the relay. Show agent connection state and pending-command confirmation/result states. Keep the existing command selector and AI analysis.
4. **History and deployment:** make history user-scoped; configure relay and AI credentials using deployment secrets; document Fedora installation and startup.
5. **Verification:** test disconnected agent, invalid credentials, expired/replayed requests, path traversal/symlinks, oversized output, timeouts, and normal command results.

## Important deployment decision

The relay provider/deployment target must be selected before implementing the transport code. Without that choice, writing a purportedly working Streamlit-to-agent connection would be guesswork. The app cannot securely connect to a visitor's terminal using Streamlit alone.
