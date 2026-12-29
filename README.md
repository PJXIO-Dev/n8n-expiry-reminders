# Expiry reminders with n8n

Licences, contracts and insurance expire, and nobody notices until it is too late. This n8n workflow reads a list in Excel every work morning at 8:00, and emails the person responsible, in Arabic or English, before a document expires. Every Sunday it sends the manager one report.

![The workflow in n8n](docs/workflow.png)

**بالعربية:** يقرأ قائمة وثائق الشركة كل صباح عمل الساعة 8:00، ويرسل تذكيرًا إلى المسؤول قبل انتهاء الوثيقة، وتقريرًا أسبوعيًا إلى المدير كل يوم أحد.

## What it does

| When | What happens |
|---|---|
| Sunday to Thursday, 8:00 (Riyadh time) | Each owner gets one email 30 days before the date, one 7 days before, and one after it has passed |
| Every Sunday, 8:15 | The manager gets a table of everything that expires in the next 90 days |
| When something goes wrong | IT gets an email |

## Made for the days when things go wrong

- **Nobody gets the same reminder twice.** Each sent reminder is written to a log. When the date in the list changes, the reminders start again.
- **A missed day is not a missed reminder.** If a reminder falls on a weekend, or the computer was off, it goes out on the next work day.
- **One bad address does not stop the others.** Emails go out one at a time. A failed one is tried three times. Then IT is told, and it is tried again on the next work day.
- **It does not fail quietly.** A missing list, an empty list, or a row without a valid date or email is reported to IT.

## Try it

You need Docker, and Python 3 for the test inbox. No real email is sent.

1. Start the test inbox. It shows the emails at http://127.0.0.1:8095:

```bash
python3 test_inbox.py
```

2. Start n8n, and open http://localhost:5678:

```bash
docker compose up
```

3. In n8n, choose **Import from file** and pick `workflow.json`.
4. Open **Email the owner** and make an SMTP credential: host `host.docker.internal`, port `1025`, SSL off, no user and no password. Choose it in the three email steps.
5. Click **Execute workflow**. Turn on **Active** to let the schedule run it.

On Linux, Docker cannot reach a server that listens only on `127.0.0.1`. Start the inbox with `python3 test_inbox.py 172.17.0.1` instead. That is the usual address of this computer inside Docker.

The dates in `files/documents.xlsx` were chosen for the end of December 2026. Change a few of them to a date in the next 30 days to see reminders.

**Your own list:** keep the column names `Document`, `Owner`, `Email`, `Language` (`ar` or `en`) and `Expiry date`. The file names, the days and the addresses are in the **Settings** step. The address in **Tell IT** is set in that step itself.

## Tests

The rules for dates, wording and bad rows are in `code/`, and have 10 tests that need no n8n:

```bash
node --test
```

After you change the code, run `python3 build_workflow.py` to put it into `workflow.json`.

These cases were also run in n8n 1.121.2 with its own scheduler: a normal morning, the same list again, a renewed document, a refused address, a bad date, a missing list, an empty list, an email server that is switched off, and the Sunday report.

## Limits

- It was tested with n8n 1.121.2, started without Docker. The Docker file has not been tested. n8n says that support for version 1 ends on 31 January 2027, and version 2 has not been tested either.
- If the computer stops in the moment between sending an email and writing it to the log, that one reminder is sent again.
- "Tell IT" also uses email. If the email server itself is down, look at **Executions** in n8n.
- It was built for lists of a few hundred rows, one file and one company.

## Credits

All names, documents and addresses are invented. This project was built with an AI coding tool. The code has the MIT License. n8n has its own [licence](https://github.com/n8n-io/n8n/blob/master/LICENSE.md).
