import os
from dotenv import load_dotenv
from openai import OpenAI
import re
from backend import expense_manager, budget_allocator, reminder_system
load_dotenv()

# Connect to Groq API
client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)

def parse_and_respond(user_id: str, text: str):
    """
    Main AI function: sends prompt to Groq and interprets result.
    Returns structured data for backend + readable AI message for frontend.
    """

    # Clean and normalize user input
    query = text.strip()

    # Quick regex fallback (for offline demo or speed)
    if "add" in query.lower() and "expense" in query.lower():
        amount = _extract_amount(query)
        category = _extract_category(query)
        expense_manager.add_expense({
            "user_id": user_id,
            "name": category or "Expense",
            "amount": amount or 0.0,
            "category": category or "Misc",
            "date": expense_manager.today_iso(),
        })
        return {
            "intent": "add_expense",
            "message": f"Added new expense: {category or 'Expense'} of {amount or 0} USD."
        }

    if "show" in query.lower() and "expense" in query.lower():
        expenses = expense_manager.list_expenses(user_id)
        total = sum([e["amount"] for e in expenses])
        msg = f"You have {len(expenses)} expenses totaling {total:.2f} USD."
        return {"intent": "show_expenses", "message": msg, "data": expenses}

    if "budget" in query.lower():
        expenses = expense_manager.list_expenses(user_id)
        suggestion = budget_allocator.suggest_budget(user_id, expenses)
        msg = (
            f"Recommended Budget:\n"
            f" - Spending: {suggestion['Spending']*100:.0f}%\n"
            f" - Savings: {suggestion['Savings']*100:.0f}%\n"
            f" - Investments: {suggestion['Investments']*100:.0f}%"
        )
        return {"intent": "show_budget", "message": msg, "data": suggestion}

    if "remind" in query.lower() or "reminder" in query.lower():
        date = _extract_date(query)
        reminder_system.add_reminder({
            "user_id": user_id,
            "name": "Rent Payment",
            "date": date or "Unknown",
            "amount": 0.0,
            "notes": query
        })
        return {"intent": "add_reminder", "message": f"Reminder set for rent on {date or 'specified date'}."}

    try:
        response = client.responses.create(
            model=GROQ_MODEL,
            input=f"You are FinSync AI, a helpful finance assistant.\nUser: {query}\nAssistant:",
        )
        ai_text = response.output_text.strip()
        return {"intent": "general", "message": ai_text}
    except Exception as e:
        return {"intent": "error", "message": f"AI Error: {e}"}

def _extract_amount(text: str):
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    return float(match.group(1)) if match else None

def _extract_category(text: str):
    keywords = ["rent", "bill", "internet", "food", "shopping", "utilities", "subscription"]
    for k in keywords:
        if k in text.lower():
            return k.capitalize()
    return None

def _extract_date(text: str):
    match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    return match.group(1) if match else None