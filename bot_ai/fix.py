f = 'handlers/messages.py'
t = open(f).read()
old = 'clients = [{id: 1, fname: Тест, lname: Клиент}]  # Тестовые клиенты'
new = 'clients = get_clients(trainer_id=tid)'
t2 = t.replace(old, new)
open(f, 'w').write(t2)
print('OK' if old not in t2 else 'NOT FOUND')
