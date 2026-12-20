# Intelligent Banking Customer Onboarding POC

**AWS Generative & Agentic AI architecture | Document intelligence | Mock KYC | Workflow orchestration**

> **Status:** Core AWS onboarding workflow implemented in the supplied CloudFormation template; individual deployment and test outcomes must be verified in the target AWS account. Generative/agentic AI integration is **designed but not yet operational** because agent creation/access is blocked. This is a learning/demo POC, not a production banking solution.

## 1. Project goal

Demonstrate how AWS services can reduce manual effort in banking customer onboarding by automating document ingestion, extracting identity information, applying deterministic validation, running a **simulated** KYC check, and tracking onboarding progress. The future-state architecture adds Claude-based conversational assistance and AgentCore tool execution while keeping final decisions under human control.

**Business problem:** Onboarding commonly involves fragmented data capture, manual document checks, verification steps and exception handling. The POC explores a more consistent, auditable workflow without accessing real customer records.

## 2. MVP scope

| Capability | Service / implementation | Current status |
|---|---|---|
| Create onboarding application | API Gateway HTTP API + AWS Lambda | Included in CFT |
| Upload synthetic identity document | S3 presigned PUT URL | Included in CFT |
| Extract document text | Amazon Textract `DetectDocumentText` via Lambda | Included in CFT |
| Compare customer name | Validation Lambda (simple case-insensitive match) | Included in CFT |
| Simulated KYC verification | Lambda with `CUST001`/`CUST002`/`CUST003` fixtures | Included in CFT |
| Coordinate processing | AWS Step Functions Standard workflow | Included in CFT |
| Persist application state | Amazon DynamoDB | Included in CFT |
| Observability | Lambda CloudWatch logs, Step Functions execution history | Basic capability |
| Claude conversational onboarding | Amazon Bedrock | Planned, not demonstrated |
| Agentic KYC tool invocation | AgentCore Harness/Gateway + Lambda | Planned, access blocked |
| Human reviewer callback and final decision | Step Functions callback + authenticated reviewer | Planned, **not implemented** |
| Cognito, Guardrails, KMS customer-managed keys, VPC | Enterprise reference architecture | Not provisioned by fast POC CFT |

**Scope exclusions:** Real KYC/AML, actual banking systems, account opening, automatic approval, real customer PII, and production compliance certification.

## 3. Architecture

The intended design separates deterministic orchestration from AI reasoning:

- **API layer:** API Gateway and onboarding Lambda create an application and issue a short-lived S3 upload URL.
- **Document intelligence:** S3 stores a synthetic PNG; Document Processing Lambda calls Textract; Validation Lambda checks the extracted text.
- **Workflow:** Step Functions invokes document extraction, validation, mock KYC and status persistence in sequence.
- **Data:** DynamoDB stores application and verification status.
- **Future agent layer:** Claude/AgentCore Harness chooses an allowlisted KYC tool, exposed via AgentCore Gateway and Lambda. AI findings are advisory.
- **Human control:** A reviewer should make any final approval/rejection; the current workflow only sets `PENDING_HUMAN_REVIEW`.

See `architecture/` for the editable draw.io reference architecture. **The reference diagram contains future-state components beyond the deployed MVP.**

## 4. Implemented process flow

1. Client calls `POST /applications` with a synthetic customer name.
2. API Lambda creates a DynamoDB record and returns an `applicationId` plus presigned S3 PUT URL.
3. Client uploads a synthetic PNG directly to S3 using `Content-Type: image/png`.
4. Client calls `POST /start` with the application ID and synthetic customer reference.
5. API Lambda checks that the object exists and starts Step Functions.
6. Document Lambda invokes Textract to detect text in the uploaded image.
7. Validation Lambda compares the submitted name with the extracted text and returns `MATCH` or `REVIEW_REQUIRED`.
8. KYC Lambda returns a deterministic mock status, or optionally invokes an **already configured** Bedrock Agent if its ID and alias are supplied.
9. Persistence Lambda updates DynamoDB to `PENDING_HUMAN_REVIEW`.
10. Client calls `GET /applications/{applicationId}` to view the current status.

**Note:** Step Functions controls the process. The CFT does **not** wait for or record an actual human decision. Its optional Bedrock Agent path is not a configured, tested agent integration.

## 5. Repository structure

Recommended organization:

```text
banking-onboarding-agentic-ai-poc/
├── README.md
├── infrastructure/
│   └── Banking_Onboarding_Fast_POC_CFT.yaml
├── architecture/
│   └── Banking_Onboarding_Clean_Main_Flow.png
├── docs/
│   └── Banking_Onboarding_Complete_Badge_POC_Presentation.pptx
├── evidence/
│   └── README.md                  # Redacted screenshots and test outcomes
└── tests/
    └── README.md                  # Synthetic scenarios and results
```

The Lambda implementations in the initial CFT are **inline** in `AWS::Lambda::Function` resources; a separate `lambda/` directory is an optional refactor.

## 6. Prerequisites

- AWS development account with permissions to create CloudFormation, Lambda, IAM roles, API Gateway, S3, DynamoDB and Step Functions resources, and invoke Textract.
- Region `ap-south-1` (Mumbai) for the example deployment.
- AWS Console or AWS CLI, Postman (or equivalent), and a synthetic PNG identity document.
- An AWS Budget alert, since Textract, API calls, storage and model usage may incur charges.
- **No Bedrock access is required** for the mock-only baseline. Actual agentic AI requires approved Bedrock/AgentCore access and additional implementation.

## 7. Deploy the baseline

1. Open **AWS CloudFormation** in `ap-south-1`.
2. Choose **Create stack → Upload a template file** and select `infrastructure/Banking_Onboarding_Fast_POC_CFT.yaml`.
3. Use stack name `banking-onboarding-poc`.
4. Leave `AgentId` and `AgentAliasId` **blank** for mock-only execution.
5. Acknowledge IAM resource creation and create the stack.
6. After `CREATE_COMPLETE`, copy these outputs: `ApiUrl`, `DocumentsBucket`, `ApplicationsTable`, `StateMachineArn`.

The baseline template creates a **public, unauthenticated HTTP API with permissive CORS**. Use only in an isolated test account with fabricated data. Do not expose it to real customers.

### API 1: Create an application

`POST {ApiUrl}/applications`

```json
{"customerName":"Senthil Kumar"}
```

Expected HTTP `201` response fields: `applicationId`, `documentKey`, `uploadUrl`, `uploadContentType`.

### API 2: Upload the synthetic PNG

Send a `PUT` to the **complete returned** `uploadUrl`, using binary PNG data and the header `Content-Type: image/png`. Do not alter the signed URL. A successful S3 upload typically returns HTTP `200`.


### API 3: Start the workflow

`POST {ApiUrl}/start`

```json
{"applicationId":"REPLACE_WITH_RETURNED_ID","customerReference":"CUST001"}
```

Expected HTTP `202` with `executionArn`. Inspect the execution in **Step Functions**.

### API 4: Check status

`GET {ApiUrl}/applications/{applicationId}`

On a successful mock-only run, the record should show `onboardingStatus: PENDING_HUMAN_REVIEW`, plus validation and KYC statuses. A workflow execution marked `SUCCEEDED` means automated processing finished, **not** that a bank customer was approved.

## 8. Synthetic test cases

| Test | Input | Expected result |
|---|---|---|
| TC01 | PNG contains `Senthil Kumar`, submitted name matches, `CUST001` | `MATCH`, mock KYC `PASS`, pending human review |
| TC02 | Submitted name differs from extracted text | `REVIEW_REQUIRED` |
| TC03 | `CUST002` | Mock KYC `REVIEW` |
| TC04 | `CUST003` | Mock KYC `FAIL` |
| TC05 | Missing uploaded S3 object | `/start` returns an error; no workflow started |
| TC06 | Unreadable / blank image | Document extraction raises an error; workflow fails after configured retry |

These are **expected** results, not claims that every test has been executed. Record actual execution IDs, timestamps, outputs and outcomes in `tests/`.

## 9. Agentic AI: design and blocker

**Designed flow:** Step Functions → AgentCore Harness (Claude) → AgentCore Gateway tool `verifyCustomerKYC` → KYC Lambda → structured result → workflow → human review.

Suggested tool inputs:

```json
{"applicationId":"APP001","customerReference":"CUST001"}
```

Suggested tool response:

```json
{"applicationId":"APP001","customerReference":"CUST001","kycStatus":"PASS","verificationType":"MOCK_KYC","requiresHumanApproval":true}
```

**Current limitation:** Bedrock Agents Classic action groups are unavailable in the account. An attempt to create a Claude Managed Agent returned CloudTrail `CreateAnthropicAgent: AccessDenied` in `ap-south-1`. AgentCore Harness/Gateway tool invocation has **not** been demonstrated. The Classic action-group Lambda event/response envelope must not be reused unchanged as a Gateway tool contract.

**Next steps:** Obtain authorized access, adapt the KYC Lambda to the supported tool contract, test one real tool invocation, capture a trace, and then integrate it into Step Functions.

## 10. Evidence for IBM Generative & Agentic AI Architect badge

Attach **genuine, redacted** evidence:

| ID | Evidence | What it proves |
|---|---|---|
| E01 | CloudFormation `CREATE_COMPLETE` screenshot | Infrastructure deployment |
| E02 | S3 object and synthetic document | Upload and storage |
| E03 | Textract / Document Lambda output | Document intelligence |
| E04 | Validation Lambda output | Deterministic field checking |
| E05 | Step Functions execution graph and ARN | Workflow orchestration |
| E06 | DynamoDB status record | State persistence |
| E07 | CloudWatch KYC Lambda log | Mock verification execution |
 
### Architecture decisions

- **Step Functions over AI-controlled workflow:** Deterministic transitions and auditable execution.
- **Textract over LLM-only OCR:** Dedicated document text extraction.
- **Lambda validation:** Explicit, testable business rules.
- **Mock KYC:** Demonstrates integration safely without external regulatory claims.
- **Human decision boundary:** AI cannot independently approve or reject accounts.

## 11. Security, limitations and cleanup

- Use **synthetic data only**. Never commit customer PII, credentials, IAM secrets, session tokens, presigned URLs or unredacted logs.
- The fast CFT is **not production hardened**: it has no API authentication, no reviewer callback, and no Bedrock Guardrails configuration. S3 uses SSE-S3 rather than a customer-managed KMS key.
- Review AWS costs. CloudFormation itself has no additional service fee, but resources can incur usage charges.
- Before deleting the stack, **empty the S3 bucket**; CloudFormation cannot remove a nonempty bucket. Confirm all resources were deleted afterward.

## 12. Summary

This POC demonstrates a serverless AWS banking onboarding foundation: API-based application creation, synthetic document storage, Textract extraction, Lambda validation, deterministic mock KYC, Step Functions orchestration and DynamoDB status tracking. It also documents a future-state Claude/AgentCore architecture with human oversight.

**Project owner / architecture contributor:** Veerapandiyan Pari.
