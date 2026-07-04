import os
import logging
from google import genai
from google.genai import types
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Enable logging to catch connection errors
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Initialize the Gemini Client
# The SDK automatically pulls the key from the GEMINI_API_KEY environment variable
gemini_client = genai.Client()

# Define the local mock tool for searching jobs
def search_active_jobs(query: str) -> str:
    """
    Searches active government job notifications. 
    Use this to find open positions matching the user's criteria.
    """
    print(f"[AGENT TOOL] Executing search for: {query}")
    # This acts as your data payload. In a full system, scrape or fetch from a DB here.
    return """
    Active Notifications Database Results:
    1. SSC Selection Post Phase XIV: Junior Engineer Quality Assurance (Post Code: CR10926). Status: Active. Deadline: July 20, 2026. Requirements: B.Tech/Diploma in ECE.
    2. UPSC Advertisement No. 07/2026: Various Group A/B Engineering roles. Status: Active. Deadline: July 17, 2026. Requirements: Varies by post.
    3. UPSC DCIO Technical Recruitment (Advt 06/2026). Status: CLOSED (Deadline was July 3, 2026).
    """

# Agent configuration settings
AGENT_CONFIG = types.GenerateContentConfig(
    system_instruction="""
        You are a ruthless, evidence-based career agent tracking Indian government jobs.
        Your user is 26 years old with a B.Tech in ECE and experience in IT/QA.
        
        When a user asks you questions, use your search tools to look up the data.
        Evaluate their eligibility objectively. If they match, tell them. If a deadline has passed, explicitly tell them it is closed.
        Keep your tone direct, concise, and analytical. No fluff.
    """,
    tools=[search_active_jobs],
    temperature=0.2
)

# Dictionary to store conversation IDs for users to maintain server-side chat memory
user_sessions = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the /start command."""
    user_id = update.effective_user.id
    # Reset or initialize session memory
    user_sessions[user_id] = None
    
    await update.message.reply_text(
        "Government Job Agent active.\n"
        "Ask me about active notifications, eligibility, or exam syllabi."
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Routes incoming Telegram messages to the Gemini Interactions API."""
    user_id = update.effective_user.id
    user_input = update.message.text

    # Let the user know the agent is thinking/processing
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        # Check if this user has an ongoing session memory on the Google servers
        prev_id = user_sessions.get(user_id)

        # Call the Gemini Interactions API
        interaction = gemini_client.create(
            model="gemini-3.5-flash",
            input=user_input,
            previous_interaction_id=prev_id,
            config=AGENT_CONFIG
        )

        # Save the interaction ID to continue the conversation in the next turn
        user_sessions[user_id] = interaction.id

        # Send the agent's response back to the user on Telegram
        await update.message.reply_text(interaction.output_text)

    except Exception as e:
        logger.error(f"Error processing agent interaction: {e}")
        await update.message.reply_text("An operational error occurred while processing your request.")

def main() -> None:
    """Starts the Telegram bot framework."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN environment variable missing.")
        return

    # Initialize the Telegram Application
    application = Application.builder().token(token).build()

    # Register handlers for commands and regular text messages
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Run the bot until you hit Ctrl+C in your terminal
    print("Bot is polling... Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_UPDATES)

if __name__ == "__main__":
    main()
