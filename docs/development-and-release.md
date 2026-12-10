# Running Noir locally

Use Python 3.14, Node 22 and npm. From the repository root run `make dev`. Open http://127.0.0.1:3000. The launcher migrates a dedicated SQLite database in backend/dev.sqlite3 and serves the API and WebSockets on port 8000. Ctrl+C stops both servers. If dependencies change, update the environment with `backend/venv/bin/python -m pip install -r backend/requirements.txt` and `npm --prefix frontend ci`.

Set OPENAI_API_KEY in the shell or backend/.env for draft generation and experiment suggestions. NOIR_DRAFT_MODEL optionally selects the model. Run `make install` from the repository root with the Go version specified in cli/go.mod. From the project you want to connect, run `noir --local login`, then `noir --local connect <project-code>`. Subsequent commands read the saved API URL from that workspace. Use the [six-phase walkthrough](testing-ai-phases.md) to exercise the features.

# Releasing from GitHub

Pull requests run project API tests, migration checks, Go CLI tests, TypeScript checks and a frontend build. A push to main or a manual Release Noir run repeats these checks, builds the production frontend, publishes a commit-tagged ECR image, updates AWS, checks the public API and publishes the Vercel build.

Configure the GitHub **production** environment before the first release:

| Setting | Value |
| --- | --- |
| Secrets AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY | Deployment identity allowed to push to the ECR repository and update the chosen service. ECS deployment also requires permission to register the task definition and pass its roles. |
| Variable PRODUCTION_API_URL | Public HTTPS API origin without an /api suffix. |
| Variables AWS_REGION and ECR_REPOSITORY | Default to ap-south-2 and noir-backend. |
| ECS_CLUSTER, ECS_SERVICE and optionally ECS_CONTAINER | Existing ECS service and backend container (default noir-backend). |
| APP_RUNNER_SERVICE_ARN | For an existing App Runner ECR service, set this variable instead of the ECS settings. |
| Secrets VERCEL_TOKEN, VERCEL_ORG_ID and VERCEL_PROJECT_ID | Deployment credentials and IDs for the existing frontend project. Set its root directory to frontend in Vercel. |

Set OPENAI_API_KEY on the **AWS runtime** through its secret configuration. Configure its persistent PostgreSQL connection, Redis, Django SECRET_KEY, ALLOWED_HOSTS, BACKEND_BASE_URL, FRONTEND_BASE_URL and permitted frontend CORS/CSRF origins. Keep RUN_MIGRATIONS enabled. Set VITE_API_BASE_URL and VITE_APP_URL to the production origins in the Vercel production environment. For a single gated release, disable independent production deployments from Vercel's Git integration. If production deployment protection is enabled, configure a public health URL or an approved smoke-check identity.

The workflow uses existing hosting resources. The frontend release includes Go CLI binaries built from the release commit. To check a release, inspect the Release Noir job, visit the production frontend, sign in and run the six-phase walkthrough against a disposable cloud project.
