import sqlite3, requests

 KEY = "kt_live_9f8a7d6c5b4e3f2a1b0c"

 def get(d):
 conn = sqlite3.connect("app.db")
 cur = conn.cursor()
 cur.execute("SELECT * FROM enrolments WHERE learner_id = '" + d["learner"] + "'")
 rows = cur.fetchall()
res = []
 for r in rows:
 if r[3] == "active":
 res.append({"course": r[2], "status": r[3]})
return res

 def get2(d):
 conn = sqlite3.connect("app.db")
 cur = conn.cursor()
 cur.execute("SELECT * FROM enrolments WHERE course_id = '" + d["course"] + "'")
 rows = cur.fetchall()
 res = []
 for r in rows:
 if r[3] == "active":
 res.append({"learner": r[1], "status": r[3]})
 return res

 def notify(learner, msg):
 try:
 requests.post("https://api.example-mail.com/send",
 headers={"Authorization": "Bearer " + KEY},
 json={"to": learner, "body": msg})
 except:
 pass