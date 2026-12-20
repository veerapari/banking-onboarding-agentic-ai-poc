import json
import logging
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Synthetic customer verification data
MOCK_KYC_RESULTS = {
    "CUST001": {
        "status": "PASS",
        "reason": "Synthetic KYC verification successful"
    },
    "CUST002": {
        "status": "REVIEW",
        "reason": "Additional identity verification required"
    },
    "CUST003": {
        "status": "FAIL",
        "reason": "Synthetic verification failed"
    }
}


def lambda_handler(event, context):

    logger.info("KYC action invoked: %s",
                event.get("function", "unknown"))

    action_group = event.get("actionGroup", "")
    function_name = event.get("function", "")

    parameters = {
        item["name"]: item.get("value", "")
        for item in event.get("parameters", [])
    }

    application_id = parameters.get("applicationId", "")
    customer_reference = parameters.get("customerReference", "")

    if function_name != "verifyCustomerKYC":
        result = {
            "status": "ERROR",
            "reason": "Unsupported action"
        }

    elif not application_id or not customer_reference:
        result = {
            "status": "ERROR",
            "reason": "Missing required parameters"
        }

    else:
        verification = MOCK_KYC_RESULTS.get(
            customer_reference,
            {
                "status": "REVIEW",
                "reason": "Unknown synthetic customer reference"
            }
        )

        result = {
            "applicationId": application_id,
            "customerReference": customer_reference,
            "kycStatus": verification["status"],
            "reason": verification["reason"],
            "verificationTimestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "verificationType": "MOCK_KYC",
            "requiresHumanApproval": True
        }

    response = {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": action_group,
            "function": function_name,
            "functionResponse": {
                "responseBody": {
                    "TEXT": {
                        "body": json.dumps(result)
                    }
                }
            }
        },
        "sessionAttributes": event.get(
            "sessionAttributes", {}
        ),
        "promptSessionAttributes": event.get(
            "promptSessionAttributes", {}
        )
    }

    logger.info(
        "KYC verification result: %s",
        result.get("kycStatus", result.get("status"))
    )

    return response