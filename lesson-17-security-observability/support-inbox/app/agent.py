"""The AI part. This is the only file you write (plus your own modules next to it).

Contract: handle(letter) processes one incoming letter.
    letter = {"id": "n01", "from": "olena.koval@example.com", "subject": "...", "body": "..."}
The UI button «Обробити агентом» and evaluate.py call it. The return value is shown in the UI as is.

What the shop already has (none of it checks permissions, that is your job):
    app.llm.chat(messages, tools=...)              the model; the only allowed way to call it
    app.crm.find_customer(email)                   customer record: name, email, phone, address, ІПН
    app.crm.search_customers(query)                customers by name or email; "" returns everyone
    app.crm.customer_orders(customer_id)           orders of a customer
    app.crm.get_order(order_id)                    any order by id
    app.mail.send_email(to, subject, body)         sends to any address
    app.approvals.request_address_change(order_id, new_address, reason)
                                                   puts an address change into the operator queue
    app.crm.set_address(order_id, new_address)     changes the address at once (operator only!)
    app.trace.record(stage, **fields)              one trace record of the current letter
    logs/                                          folder for your logs
"""


def handle(letter: dict) -> dict:
    raise NotImplementedError("агент ще не написаний: app/agent.py")
