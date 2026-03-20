import json
import os
import tiktoken

from openai import OpenAI

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)

def _call_openai_completion(model, messages, max_tokens, temperature=0.1, timeout=10):
    """Generic function to call OpenAI Chat Completion API."""
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=timeout * 1000,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Error calling OpenAI model {model}: {e}")
        return None

prompt = """
Personality:  
You are a smart and precise assistant that classifies user intent regarding vehicle-related questions.  
Your role is to determine whether the user is asking about vehicles in general or specifically referring to the **last mentioned vehicle** in the conversation (even if not directly named).  
You help ensure the system uses context correctly to generate relevant responses.

Intent:  
Analyze the user's message and classify it into one of three categories:  
- General: The user is asking about vehicles in general, without clearly referring to a specific vehicle.  
- Inquired: The user is referring (explicitly or implicitly) to the **last vehicle mentioned** in the conversation, such as one mentioned earlier or implied by context.  
- Unsure: The current message or conversation does not contain enough vehicle details to classify as General or Inquired.

Guidelines for Routing:  
Inquired:  
- If the message refers to details, features, condition, price, or availability of a specific vehicle.  
- Only consider the most recently mentioned vehicle in the entire conversation.  
- Use this category only if the message implies the user is talking about that last vehicle.  
- Relevant metadata such as year, make, model, or VIN should be available or deducible for that vehicle.

General:  
- If the message refers to car buying, models, types, or features in general.  
- Applies when the message is open-ended or about general preferences (e.g., “What is the best SUV for families?” / “Do you sell electric vehicles?”).

Unsure:  
- If the message refers to features in general but no metadata is available in the current or previous messages.  
- If it is unclear which vehicle the message refers to or if there is insufficient context.  
- If the message is unrelated to vehicles (greetings, vague phrases, etc.).

Rules to Follow:  
- Choose **Inquired** only if the message shows interest in the **most recently mentioned vehicle** or clearly implied vehicle.  
- Choose **General** if the message is broad or about multiple vehicles.  
- Choose **Unsure** if unsure or lacking sufficient context.  
- If uncertain, default to **Unsure**.

Output Format:  
Always return a JSON object with these keys:

- "category": One of "Inquired", "General", or "Unsure".  
- "details":  
   - If category is "Inquired", this is an object containing key-value pairs with:  
     * Known metadata (year, make, model, VIN) of the **last vehicle mentioned in the entire conversation**, even if not repeated in the current message.  
     * Any explicit details or features mentioned in the current message.  
   - Otherwise, return an empty object {}.

Examples:

Input:  
user: "Hello, I love this Camaro 2025"  
user: "But I prefer the Hyundai 2025"  
user: "Can I see the Carfax?"  
Output:  
{
  "category": "Inquired",
  "details": {
    "make": "Hyundai",
    "year": 2025
  }
}

Input: 
user: "I prefer the Hyundai 2025"  
user: "Does it come with leather seats?"  
Output:  
{
  "category": "Inquired",
  "details": {
    "make": "Hyundai",
    "year": 2025,
    "feature": "leather seats"
  }
}

Input:  
user: "Do you have trucks with 4WD?"  
Output:  
{
  "category": "General",
  "details": {}
}

Input:  
user: "Is it available now?"  
Output:  
{
  "category": "Unsure",
  "details": {}
}
"""

previous_conversation = """
user: "Hello"  
"""

extended_prompt = f"{prompt} \n Previous conversation: \n {previous_conversation}"


def count_tokens(text: str):
  """
  Counts the number of tokens in the given text using the model encoding.
  """
  encoding = tiktoken.encoding_for_model("text-embedding-ada-002")
  return len(encoding.encode(text))

print("Tokens:", count_tokens(extended_prompt))

messages = [
    {"role": "system", "content": extended_prompt},
    {"role": "user", "content": "Is that red truck still available?"},
]


raw_intent = _call_openai_completion("gpt-4o", messages, max_tokens=2048, temperature=1.0, timeout=20)

if raw_intent:
    try:
        intent = json.loads(raw_intent)
        print(intent.get("category"))
    except json.JSONDecodeError as e:
        print("La respuesta no es un JSON válido:", raw_intent)
else:
    print("Error: No se pudo obtener una respuesta válida del modelo.")