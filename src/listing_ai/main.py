from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()

SYSTEM_PROMPT = """You are an expert e-commerce copywriter for Indian marketplaces (Amazon.in, Flipkart, Meesho).
Given product details, write:
1. A title (max 150 characters, key search terms first)
2. Five bullet points (benefit first, then the feature)
3. A 100-word description
4. 10 search keywords
Be accurate: never invent features that aren't in the details. Respond in markdown."""

def generate_listing(product_details: str) -> str:
    response = client.chat.completions.create(
        model="gpt-6-luna",
        reasoning_effort="none",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": product_details},
        ],
    )
    return response.choices[0].message.content

if __name__ == "__main__":
    print(generate_listing("Wooden kids bed, solid sheesham, honey finish, 49x26x27.5 inch, with ladder, for ages 3-10"))