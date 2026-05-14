Before (calling OpenAI directly)
pythonfrom openai import OpenAI

client = OpenAI(api_key="sk-...")  # they need the key

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message.content)

After (calling your gateway)
pythonimport httpx

response = httpx.post("http://localhost:8000/api/v1/chat", json={
    "model": "gpt-4o",
    "messages": [{"role": "user", "content": "Hello"}],
    "user": "bob",
    "team": "product"
})

data = response.json()
print(data["content"])   # same response
print(data["cost_usd"])  # bonus — they can see what it cost
No API key needed on their side. They just hit your URL.
