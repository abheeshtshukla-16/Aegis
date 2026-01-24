from langchain_core.tools import tool
import stripe
from dotenv import load_dotenv
import os
import time
import random

load_dotenv()
stripe_key = os.getenv("STRIPE_API_KEY")
if stripe_key:
    stripe.api_key = stripe_key
else:
    print("Please enter a valid Stripe Secret Key")

@tool
def process_refund_tool(amount: float, charge_id: str = None, order_id: str = None) -> str:
    """
    Initiates a REAL financial refund via Stripe (Test Mode).
    CRITICAL: Only call this if the user EXPLICITLY requests a refund. 
    
    ARGS:
    - amount: The amount in DOLLARS (e.g., 50.50). The system will convert this to cents.
    - charge_id: The Stripe Transaction ID (starts with 'ch_' or 'pi_'). 
                 IF MISSING: You must ask the user for it, or use the order_lookup_tool first to find it.
    - order_id: Optional. If provided, we can try to look up the charge ID internally.
    """
    print(f"\n [Tool LOG]: Processing Refund of ${amount}")

    if not charge_id:
        return "ERROR: I need a Stripe Charge ID (starts with 'ch_') to process a refund. Please ask the user for it or look it up."
    try:
        amount_cents = int(amount*100)
    except ValueError:
        return "Invalid amount format"
    
    try:
        refund = stripe.Refund.create(
            charge=charge_id,
            amount=amount_cents,
            reason="requested_by_customer",
            metadata={"customer_reason": reason}
        )
        return f"SUCCESS: Refund {refund.status}. Stripe ID: {refund.id}"
        
    except stripe.error.StripeError as e:
        return f"ERROR: Stripe Declined: {e.user_message}"
    except Exception as e:
        return f"ERROR: System Failure: {str(e)}"
    
@tool
def process_replacement_tool(order_id : str, item_name : str) -> str:
    """
    Trigger a replacement shipment from the warehouse.
    Use this when the product recieved by the user is damaged, missing or if there is a size issue.
    """
    print(f"\n[Tool Log] Warehouse, shipment replaced {item_name} for order id {order_id} ")
    time.sleep(1.5)

    #generating a dummy shipment message:
    tracking_id = random.randint(10000,99999)
    print(f"\n Succesfully created a Replacemnt order. Tracking ID {tracking_id}")

@tool
def process_lookup_tool(order_id : str) -> str:
    """
    Fetches the order status from a SQL database.
    Input Format : 'ORD-123'
    """
    print(f"\n [Tool Log]: Querying the status for {order_id}")
    time.sleep(1)

    #created a mock sql db here :
    mock_db = {
        "ORD-123": "Shipped - Arriving Tomorrow",
        "ORD-456": "Delivered - Left on Porch",
        "ORD-789": "Processing - Warehouse Delay",
        "ORD-999": "Cancelled - Refunded",
        "ORD-000": "Returned"
    }

    clean_id = order_id.strip().upper()
    status = mock_db.get(clean_id)

    if status:
        return f"Order {clean_id} Status: {status}"
    else:
        return f"Error : Order ID '{clean_id}' not found in database"

@tool
def policy_rag_tool (query : str) -> str:
    """
    Searches the knowledge base for company policies.
    Use this for questions about returns, shipping times, or warranty.
    """
    print(f"\n [Tool Log] Searching the VectorDB performing a semantic search")
    time.sleep(1)
    q = query.lower()
    # created a mock rag logic will have a rag implemented here in the final finished product or in the updates which i will add in the future
    q = query.lower()
    if "return" in q or "refund" in q:
        return "POLICY: Items can be returned within 30 days for a full refund."
    if "shipping" in q or "how long" in q:
        return "POLICY: Standard shipping is 3-5 business days."
    if "warranty" in q:
        return "POLICY: All electronics have a 1-year warranty."
    
    return "RESULT: No specific policy found in the knowledge base."



