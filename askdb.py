from llm import ask_llm
from google.genai import types

SYSTEM = "You are a SQL generator, output only a single SELECT statement. No explanation, no markdown, no comments. If you can't answer just say sorry"
history = [] #history list

while True:
    user_text = input("You: ") #users query
    if user_text.strip().lower() in ("quit", "exit"):
        break #breaks/stops when user enters quit or exit
    history.append(types.Content(role="user", parts=[types.Part(text=user_text)])) #appends the users texts into the history
    reply = ask_llm(history, system=SYSTEM, temperature=0) #calling the function ask_llm from llm.py
    print("AI:", reply)#prints AI reply
    history.append(types.Content(role="model", parts=[types.Part(text=reply)])) #appends AI reply to the history