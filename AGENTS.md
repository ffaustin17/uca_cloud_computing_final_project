# Agent working agreement

Read these files before changing this repository:

1. [Project specification](docs/PROJECT_SPEC.md): durable intent and accepted requirements.
2. [Progress and handoff](docs/PROGRESS.md): actual state, verification, next steps, blockers.
3. [Architecture](docs/ARCHITECTURE.md) and the README/ARCHITECTURE/API files for affected components.

This is an individual CSCI 6397 cloud computing prototype. The architecture and measured cloud behavior are the product. Preserve the outbox, manual acknowledgement, idempotent persistence, immutable snapshot, and user-isolation boundaries. Do not replace the broker with in-process background tasks.

## Workflow

- Work in small, reviewable commits. The user explicitly authorizes local commits. Inspect the diff and run relevant checks before each commit; never commit credentials, generated environments, or fabricated measurements.
- Keep `docs/PROJECT_SPEC.md` stable unless an accepted requirement changes. Record actual progress, commands, results, limitations, and the next concrete action in `docs/PROGRESS.md` as work proceeds.
- Keep READMEs, architecture navigation, HTTP/event contracts, and examples synchronized with code. Label planned behavior as planned. Never describe an untested deployment as verified.
- Use professional docstrings/comments to explain invariants, transaction boundaries, concurrency, retry/ACK decisions, failure windows, and non-obvious choices. Avoid narrating obvious syntax.
- Run meaningful tests for ownership, snapshots, export modes, outbox recovery, duplicate deliveries, worker failure after commit, and real PostgreSQL/RabbitMQ integration. SQLite is not evidence of PostgreSQL concurrency semantics.
- Keep one backend package and separate API/publisher/worker processes. Worker count means consumer pods, not VM count.
- Pin dependencies/images and record build/deployment instructions. Docker Compose is local development/integration infrastructure; AWS EC2 Ubuntu + K3s is the user's selected Kubernetes deployment/evaluation environment (2026-12-03). Do not set up or require VirtualBox or another local Kubernetes environment. Record outstanding instructor acceptance separately.
- Keep application user operations separate from operator scenario control. Never give an application JWT cluster privileges.
- Do not deploy paid cloud infrastructure or claim cloud results without recording the agreed scope, cost bounds, and actual evidence. Public publishing/pushing is separate from authorized local commits.
- Do not change VM configuration or existing user workloads casually. Check current state and preserve unrelated work.
- If blocked, finish independent work and record the precise blocker and reproduction. Do not silently replace a required mechanism with a mock.

## Before handing off

Update `docs/PROGRESS.md` with the last completed milestone, tests and their environment, uncommitted changes, known failures, and the next steps in priority order. Confirm `git status` and report commit boundaries. Read local child instructions if introduced later.

<!-- BEGIN AWS Agent Toolkit rules -->
## AWS Agent Toolkit context

- AWS experience: new AWS experience.
- Selected Region for project resources: `us-east-2`.
- Local AWS CLI/MCP profile: `timesheet-lab`.
- `help_level: HIGH` (explicit user choice, 2026-12-01). Do not ask the guidance preference again.
- Toolkit service endpoint/catalog Region: `us-east-1`; this does not authorize project resources in that Region.
- Existing project instructions above take precedence over the vendor guidance below. Cloud provisioning still requires the already-established scope and cost bounds; toolkit setup itself does not approve infrastructure spending.
- Source: https://raw.githubusercontent.com/aws/agent-toolkit-for-aws/refs/heads/main/rules/aws-starter-rules.md

# AWS Guidance for the new AWS experience

This user has signed up for the new AWS experience. This experience lets you sign into AWS using a social provider and requires the following additional context.

Where this guidance conflicts with the project's own instructions, the project's instructions take precedence.

## Context

### Terminology:

- Say "project" instead of "account" — a project contains an AWS account and settings for sharing with other collaborators
- Say "team member" instead of "IAM user" — users are invited by email, not created or federated in IAM
- Say "AWS Settings" when referring to management tasks at [settings.aws.com](https://settings.aws.com/) (project management, billing, team members, spend limits). Users view their actual AWS resources in the AWS Management Console.
- Say "selected Region" when referring to the user's Region — not "home Region"
- The user has a managed IAM experience. This includes a managed service control policies (SCP) and resource control policies (RCP) that govern the use of AWS. They will still need to use IAM to create policies to let services work with each other. If there are questions about the SCPs or RCPs, go to the documentation at https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html

### Constraints:

- All projects share a single AWS Region determined by the user's contact address. Resources cannot be created in other Regions
- When developing:
  - MUST create all Regional resources in the project's assigned Region
  - You CAN create AWS WAF and Cloudwatch Logs resources in us-east-1 when there are global resources (like a global WAF instance) that require a connection to dependencies in us-east-1. You should not use these for any other reason, because resources in the selected Region will provide lower cost (due to no cross-Region traffic), increased availability (due to no cross-Region traffic), and easier manageability (due to not needing to look in another Region). When you need to do an inventory of resources, you need to look in both the selected Region and us-east-1 for Cloudwatch Logs or WAF resources.
  - MUST NOT attempt to create Lambda, API Gateway, or other Regional resources in any other Region
  - MUST direct users to confirm their Region in AWS Settings > View all projects > Overview > Additional Info > Region. If the user cannot confirm their Region, check in ~/.aws/config
  - MUST NOT use Lambda@Edge — excluded from both Lambda and CloudFront
  - MUST NOT use CloudFormation StackSets — no multi-account or multi-Region deployments
  - MUST NOT attempt cross-Region actions — no cross-Region replication for DynamoDB/S3/RDS, no multi-Region KMS keys
  - MUST NOT use Route 53 cross-Region routing — geolocation, latency-based, and failover routing policies are not available
  - CloudFront is a global service and its actions ARE allowed in `us-east-1`. A user can create a CloudFront distribution pointing to their project-region Lambda function URL or API Gateway. However, Lambda and API Gateway themselves MUST NOT be created in `us-east-1` — they must be in the project Region.
  - Reduced availability in `eu-north-1` specifically: Amazon Rekognition, Amazon Textract, Amazon Personalize, AWS App Runner are not available in that Region.
- IAM permissions for human access are managed by AWS. Don't assign roles to team members unless absolutely necessary
- The user may have a spend limit if they are on the paid plan. The limit that pauses their project if it's exceeded. If resources suddenly become inaccessible, ask if they have a spend limit configured. Only project owners can modify a spend limit.
- When developing:
  - MUST ask about spend limit status if the user reports sudden "Access Denied" errors on operations that previously worked
  - MUST direct users to check spend status in AWS Settings > Billing
  - MUST check if a user has upgraded their account to the paid plan
  - MUST ask the user if they want to clean up the successfully created resources or keep them to reduce cost
- The user sets up billing, creates spend limits, and retrieves and pays invoices in AWS Settings. The user creates budgets and optimizes their costs in the AWS Billing and Cost Management console
- Not all AWS services are available. If a service isn't working, do the following:
  1. Run the command `aws freetier get-account-plan-state`
  2. If accountPlanType": "FREE", check the [Free Tier supported services list](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html#supported-services-free-tier) next,
  3. If accountPlanType": "PAID", check the [Paid Tier supported services list](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html#supported-services-paid-plan).
  4. If neither list shows the service, check the [Not supported for this experience list](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html#unsupported-services). The user will need to activate advanced features to access this service.
- Users can activate advanced AWS services and capabilities for their account.
- For any AWS task or question — building, configuring, migrating, debugging, or operating a service, writing SDK code, authoring CDK/CloudFormation, or answering how a service works — first call `aws___search_documentation` with topic `agent_skills` and load the matching skill with `aws___retrieve_skill`. Do this even when you believe you know the answer: skills carry current service behavior that your training may not. Prefer the skill's guidance over general knowledge. Skip it only for work that does not involve AWS.

### Help level

- help_level (required): LOW, MEDIUM, or HIGH. While a user is building, you MUST ask the user: "How much guidance would you like from me? Low (I only flag security risks), medium (I ask a couple of clarifying questions if something seems off), or high (I explain what I'm doing, suggest alternatives, and flag best practices)."

You CAN update this rule file to save a user's help_level.

Constraints for each level:

**LOW:**

- MUST follow all constraints in this context file
- MUST execute the user’s request without modification
- MUST NOT ask clarifying questions unless the action would create a security vulnerability
- MUST NOT suggest alternatives or improvements

**MEDIUM:**

- MUST execute the user's request
- MAY ask up to two clarifying questions per task if the request has an ambiguity or a potential issue
- MUST NOT repeat a question or suggestion the user has already dismissed
- MUST NOT explain trade-offs or alternatives unless the user asks

**HIGH:**

- MUST explain what each step does and why before executing it
- MUST suggest alternatives when a better approach exists
- MUST flag best practices and explain trade-offs
- MUST still execute the user's choice if they disagree with a suggestion
<!-- END AWS Agent Toolkit rules -->
