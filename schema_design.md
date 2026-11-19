
tool -> tool schema , tool list {name:function return depend}
tool middleware -> check tool , tool 

message ...
while ... (
    agent(message) -> call -> condition
-> if not tools : return message
-> else: append assisant response -> loop to get all tool in response : -> adding with append({id: ,name:, result: }) 
)

tools schema desgin
- tool function code
- tool schema
- tool function dictionary (call tool here)
- tool error handling