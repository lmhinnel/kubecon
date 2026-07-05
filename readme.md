# kubecon-prompt

A local Kubernetes lab for the KubeCon talk **"Prompt Injection Defense for Cloud-Native AI Platforms"**.

It ships two things:

1. **Multi-provider LLM chat backends** — four interchangeable Helm charts (`llm-nvidia`, `llm-openrouter`, `llm-mistral`, `llm-gg`) that each expose the same `/chat` HTTP API in front of a different provider (NVIDIA, OpenRouter, Mistral, Gemini), plus a minimal static `chatbot-ui` frontend that proxies to one of them.
2. **A prompt injection defense walkthrough** ([`lab-scenario.md`](lab-scenario.md)) demonstrating a three-layer defense (sidecar proxy, gateway rate/size limiting, audit logging) against a deliberately vulnerable mock LLM app.

## Prerequisites

- [kind](https://kind.sigs.k8s.io/) (v0.20.0+)
- [kubectl](https://kubernetes.io/docs/tasks/tools/) (v1.27+)
- [docker](https://www.docker.com/) (v20.10+)
- [helm](https://helm.sh/) (v3+)
- [helmfile](https://helmfile.io/)
- [cloud-provider-kind](https://github.com/kubernetes-sigs/cloud-provider-kind) — gives `LoadBalancer` Services (ingress-nginx) a real IP on `kind`
- An API key for whichever backend(s) you want to run: [OpenRouter](https://openrouter.ai/), [NVIDIA](https://build.nvidia.com/), [Mistral](https://console.mistral.ai/), [Google Gemini](https://ai.google.dev/)

## Repo layout

```
charts/
  llm-nvidia/       # Flask app calling NVIDIA's chat completions API
  llm-openrouter/    # Flask app calling OpenRouter's chat completions API
  llm-mistral/       # Flask app calling a Mistral agent (Conversations API)
  llm-gg/            # Flask app calling Gemini's generateContent API
  chatbot-ui/        # Static HTML/JS chat UI, nginx-proxies /chat to one backend
  cluster-issuer/    # Self-signed cert-manager ClusterIssuer for ingress TLS
values/              # Per-release Helm values (one file per chart in helmfile.yaml)
helmfile.yaml         # Declares ingress-nginx, cert-manager, cluster-issuer, all
                      # four backends, and chatbot-ui as one dependency-ordered stack
kind-config.yaml      # 1 control-plane + 2 worker node kind cluster
build-and-run.txt      # Copy-paste quickstart commands
lab-scenario.md        # Prompt injection defense lab (sidecar + gateway + audit log)
```

## Quickstart

```bash
# 1. Create the cluster
kind create cluster --config kind-config.yaml

# 2. Give kind LoadBalancer services a real IP (run in a separate terminal, needs sudo)
cloud-provider-kind

# 3. Deploy the whole stack: ingress-nginx, cert-manager, cluster-issuer,
#    all four backend apps, and chatbot-ui
helmfile sync

# 4. Add the ingress hosts to /etc/hosts (only appends entries that are missing)
kubectl get ingress -A -o jsonpath='{range .items[*]}{.status.loadBalancer.ingress[0].ip}{" "}{.spec.rules[0].host}{"\n"}{end}' \
  | while read -r ip host; do
      if [ -n "$host" ] && ! grep -qE "[[:space:]]${host}([[:space:]]|$)" /etc/hosts; then
        echo "$ip $host" | sudo tee -a /etc/hosts
      fi
    done
```

By default every backend deploys with an **empty API key**, so `helmfile sync` will succeed but the `/chat` endpoints will 401 until you supply one:

```bash
helm upgrade --install llm-nvidia ./charts/llm-nvidia -f values/llm-nvidia.yaml \
  --set nvidia.env.NVIDIA_API_KEY=nvapi-...
```

Do the same for `llm-openrouter` (`openrouter.env.OPENROUTER_API_KEY`), `llm-mistral` (`mistral.env.MISTRAL_API_KEY`), and `llm-gg` (`gemini.env.GEMINI_API_KEY`). **Never commit a real key into a `values/*.yaml` file** — pass it via `--set` or an untracked, gitignored values file.

## Backends

| Chart | Provider | Default host | Env vars (in the chart's Secret) |
|---|---|---|---|
| `llm-nvidia` | NVIDIA (`integrate.api.nvidia.com`) | `llm-nvidia.local` | `NVIDIA_API_KEY`, `NVIDIA_MODEL`, `NVIDIA_ENDPOINT`, `NVIDIA_MAX_TOKENS`, `NVIDIA_TEMPERATURE`, `NVIDIA_TOP_P` |
| `llm-openrouter` | OpenRouter | `llm-openrouter.local` | `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OPENROUTER_ENDPOINT`, `OPENROUTER_SITE_URL`, `OPENROUTER_SITE_NAME` |
| `llm-mistral` | Mistral (Conversations API, agent-based) | `llm-mistral.local` | `MISTRAL_API_KEY`, `MISTRAL_AGENT_ID`, `MISTRAL_AGENT_VERSION` |
| `llm-gg` | Google Gemini (`generateContent`) | `llm-gg.local` | `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_ENDPOINT` |

Each backend is a standalone `python:3.11-slim` + Flask app (source in `charts/<name>/files/app.py`), installed via `pip` at container start — no image build step needed. All four expose:

- `POST /chat` — `{"message": "..."}` → `{"response": "..."}`
- `GET /healthz`

Call one directly:

```bash
curl -k -X POST https://llm-nvidia.local/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello"}'
```

(`-k` because ingress TLS is self-signed by default — see [TLS](#tls) below.)

## chatbot-ui

A dependency-free static chat page (`charts/chatbot-ui/files/index.html`) served by nginx, which reverse-proxies `/chat` to a backend Service so the browser never makes a cross-origin request or needs an API key of its own. It supports attaching an image or PDF (base64-encoded client-side), though the four backend apps above don't currently read the `attachments` field — that's UI-only for now.

By default it points at `llm-nvidia`. To repoint it at a different backend, edit `values/chatbot-ui.yaml`:

```yaml
backend:
  serviceName: "llm-openrouter-llm-openrouter"  # <release>-<chart name>
```

Open `https://chat.local` (added to `/etc/hosts` by the quickstart script above).

## TLS

Ingress TLS is on by default, backed by cert-manager and a **self-signed** `ClusterIssuer` (`charts/cluster-issuer`) — there's no real domain here, so this just gets you HTTPS instead of a browser trust chain. Expect certificate warnings (`curl -k`, or click through in a browser).

## Cleanup

```bash
helmfile destroy
kind delete cluster
```

## Prompt injection defense lab

See [`lab-scenario.md`](lab-scenario.md) for a self-contained walkthrough of the three-layer defense (sidecar prompt/response scanner injected via a mutating admission webhook, NGINX ingress rate/size limiting as an Envoy stand-in, and structured audit logging) against a deliberately vulnerable mock LLM app. It's independent of the Helm charts above and uses its own `kubectl apply` manifests.
