import requests
url = 'http://127.0.0.1:8000/auth/register'
payload = {"name":"Test User","phone_number":"9876543210","email":"test@example.com","password":"password123","role_name":"farmer","farm_name":"My Farm"}
resp = requests.post(url, json=payload)
print('status', resp.status_code)
print('headers', resp.headers.get('content-type'))
print('body', resp.text)
