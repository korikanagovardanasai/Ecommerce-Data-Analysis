import requests; r = requests.post('http://127.0.0.1:8000/api/agent/chat', json={'message': 'How many customers do we have?'}); print(r.status_code); print(r.text)
