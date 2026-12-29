"""Puts the code of the `code/` folder into workflow.json. Run it after you change that code."""
import json
import uuid
from pathlib import Path

HERE = Path(__file__).parent
nodes, links = [], {}


def node(name, kind, version, x, y, parameters=None, **extra):
    nodes.append({"id": str(uuid.uuid5(uuid.NAMESPACE_URL, name)), "name": name, "type": f"n8n-nodes-base.{kind}",
                  "typeVersion": version, "position": [x, y], "parameters": parameters or {}, **extra})


def link(source, target, output=0):
    outputs = links.setdefault(source, {"main": []})["main"]
    while len(outputs) <= output:
        outputs.append([])
    outputs[output].append({"node": target, "type": "main", "index": 0})


def code(name, file, x, y, **extra):
    node(name, "code", 2, x, y, {"jsCode": (HERE / "code" / file).read_text(encoding="utf-8")}, **extra)


def email(name, x, y, to, subject, html, **extra):
    node(name, "emailSend", 2.1, x, y,
         {"fromEmail": "reminders@example.com", "toEmail": to, "subject": subject, "emailFormat": "html", "html": html,
          "options": {"appendAttribution": False}},
         credentials={"smtp": {"id": "reminders-smtp", "name": "Email server"}}, retryOnFail=True, maxTries=3, waitBetweenTries=2000, **extra)


def cron(name, x, y, expression):
    node(name, "scheduleTrigger", 1.2, x, y, {"rule": {"interval": [{"field": "cronExpression", "expression": expression}]}})


def text(name, value):
    return {"id": str(uuid.uuid5(uuid.NAMESPACE_URL, "setting " + name)), "name": name, "type": "string", "value": value}


# 1. When it runs
cron("Sunday to Thursday, 8:00", 0, 0, "0 8 * * 0-4")
cron("Every Sunday, 8:15", 0, 200, "15 8 * * 0")
node("Settings", "set", 3.4, 220, 100, {"assignments": {"assignments": [
    text("listFile", "files/documents.xlsx"), text("logFile", "files/sent_reminders.txt"), text("remindDaysBefore", "30, 7"),
    text("managerEmail", "manager@example.com")]}, "options": {}})
node("Read the list", "readWriteFile", 1, 440, 100, {"fileSelector": "={{ $json.listFile }}", "options": {}}, alwaysOutputData=True)  # a missing file must fail in the next step, not end quietly
node("Get the rows", "extractFromFile", 1, 660, 100, {"operation": "xlsx", "options": {}}, alwaysOutputData=True)  # an empty list is reported as a row with a problem
code("Clean the rows", "clean_rows.js", 880, 100)
node("Which schedule?", "if", 2.2, 1100, 100, {"conditions": {"options": {"caseSensitive": True, "typeValidation": "strict", "version": 2}, "combinator": "and", "conditions": [
    {"id": "daily", "leftValue": "={{ $('Every Sunday, 8:15').isExecuted }}", "rightValue": "", "operator": {"type": "boolean", "operation": "false", "singleValue": True}}]}, "options": {}})
for a, b in (("Sunday to Thursday, 8:00", "Settings"), ("Every Sunday, 8:15", "Settings"), ("Settings", "Read the list"), ("Read the list", "Get the rows"),
             ("Get the rows", "Clean the rows"), ("Clean the rows", "Which schedule?")):
    link(a, b)

# 2. Every work morning: remind the owners
node("Row is complete?", "if", 2.2, 1340, 0, {"conditions": {"options": {"caseSensitive": True, "typeValidation": "strict", "version": 2}, "combinator": "and", "conditions": [
    {"id": "complete", "leftValue": "={{ $json.problem }}", "rightValue": "", "operator": {"type": "string", "operation": "empty", "singleValue": True}}]}, "options": {}})
node("Read the log", "readWriteFile", 1, 1580, -160, {"fileSelector": "={{ $('Settings').first().json.logFile }}", "options": {}}, executeOnce=True, alwaysOutputData=True)
node("Get the log text", "extractFromFile", 1, 1800, -160, {"operation": "text", "options": {}}, onError="continueRegularOutput", alwaysOutputData=True)
code("Pick today's reminders", "pick_reminders.js", 2020, -160)
# One email at a time. n8n repeats a whole step when one item fails, so a group would get its emails again.
node("One at a time", "splitInBatches", 3, 2240, -160, {"batchSize": 1, "options": {}})
email("Email the owner", 2480, -160, "={{ $json.to }}", "={{ $json.subject }}", "={{ $json.html }}", onError="continueErrorOutput")
node("Note what was sent", "set", 3.4, 2720, -160, {"assignments": {"assignments": [
    {"id": "line", "name": "line", "type": "string", "value": "={{ $('One at a time').item.json.key + '\\n' }}"}]}, "options": {}})
node("Make a log line", "convertToFile", 1.1, 2940, -160, {"operation": "toText", "sourceProperty": "line", "options": {}})
node("Save the log", "readWriteFile", 1, 3160, -160, {"operation": "write", "fileName": "={{ $('Settings').first().json.logFile }}", "options": {"append": True}})
link("Which schedule?", "Row is complete?", 0)
link("Row is complete?", "Read the log", 0)
for a, b in (("Read the log", "Get the log text"), ("Get the log text", "Pick today's reminders"), ("Pick today's reminders", "One at a time"),
             ("Email the owner", "Note what was sent"), ("Note what was sent", "Make a log line"), ("Make a log line", "Save the log"), ("Save the log", "One at a time")):
    link(a, b)
link("One at a time", "Email the owner", 1)

# 3. Every Sunday: one report for the manager
code("Write the report", "weekly_report.js", 1580, 400)
email("Email the manager", 1800, 400, "={{ $('Settings').first().json.managerEmail }}", "={{ $json.subject }}", "={{ $json.html }}")
link("Which schedule?", "Write the report", 1)
link("Write the report", "Email the manager")

# 4. When something goes wrong: tell IT
node("Something failed", "errorTrigger", 1, 2480, 400)
email("Tell IT", 2940, 220, "it@example.com", "Expiry reminders need a look",
      "={{ $json.execution?.lastNodeExecuted === 'Get the rows' ? 'The list could not be read, so no reminders were sent. Please check that the Excel file is in its place.'"
      " : $json.execution ? 'The workflow stopped at: ' + $json.execution.lastNodeExecuted + '. ' + $json.execution.error.message"
      " : $json.problem ? 'Row ' + $json.row + ' of the list has ' + $json.problem + '. No reminder was sent for it.'"
      " : 'This reminder was not delivered: ' + $json.subject + ' (' + $json.to + '). It will be tried again on the next work day.' }}")
link("Something failed", "Tell IT")
link("Row is complete?", "Tell IT", 1)
link("Email the owner", "Tell IT", 1)
link("Email the owner", "One at a time", 1)

# Notes on the canvas
for name, x, y, width, height, color, words in (
        ("Note 1", -60, -90, 1080, 440, 7, "## 1. Read the list on time"),
        ("Note 2", 1540, -270, 1780, 340, 4, "## 2. Every work morning: remind the owners"),
        ("Note 3", 1540, 290, 440, 270, 5, "## 3. Every Sunday: report"),
        ("Note 4", 2420, 120, 900, 440, 3, "## 4. If something goes wrong: tell IT")):
    node(name, "stickyNote", 1, x, y, {"content": words, "width": width, "height": height, "color": color})

workflow = {"id": "expiryReminders1", "name": "Expiry reminders", "versionId": "8d0f3c52-6c0f-4f57-9f43-2d6f5f1a7b10", "active": False, "nodes": nodes, "connections": links,
            "settings": {"executionOrder": "v1", "timezone": "Asia/Riyadh", "saveManualExecutions": True}, "pinData": {}}
(HERE / "workflow.json").write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(sum("sticky" not in n["type"] for n in nodes), "steps written to workflow.json")
