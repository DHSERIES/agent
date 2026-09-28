import requests
response = requests.post(
    "https://announces-motorola-launched-ciao.trycloudflare.com/api/generate",
    json={"model":"qwen3.5:9b", 
          "prompt": "Hello, how are you?",
          "stream": False}
)
# print(response)
print(response.json()["response"])