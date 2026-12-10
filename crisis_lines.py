# 🆘 The crisis lines the site shows, and that Claude Haiku is told about.
#
# For a reader who doesn't code: this is a short list of countries where every
# number below was opened at its PRIMARY SOURCE (the service's own site or a
# government page) on VERIFIED_ON. Anywhere else, the page and Claude Haiku
# point to findahelpline.com and ask where the person is, instead of guessing.
#
# ⏰ REVIEW_BY: numbers change. After this date, `python build.py` prints a
# loud reminder, and api/server.py logs one at startup. To review: open every
# "source" link, check the number is still there, then move both dates.
# api/system_prompt.txt carries the same list (test_page.js checks they match).
#
# Claude Haiku 5.5 asked for exactly this (2026-12-10): "the system prompt should
# carry a dated, human-verified list, and someone should review it on a schedule."

VERIFIED_ON = "2026-12-10"
REVIEW_BY = "2027-03-10"

CRISIS_LINES = [
    dict(code="US", name="United States", emergency="911",
         emergency_source="https://www.samhsa.gov/mental-health/988/faqs",
         lines=[
             dict(label="988 Suicide & Crisis Lifeline: call or text 988", call="988", text="988", body="",
                  source="https://www.samhsa.gov/mental-health/988"),
             dict(label="Crisis Text Line: text HOME to 741741", call="", text="741741", body="HOME",
                  source="https://www.crisistextline.org/"),
         ]),
    dict(code="CA", name="Canada", emergency="911",
         emergency_source="https://988.ca/",
         lines=[
             dict(label="9-8-8 Suicide Crisis Helpline: call or text 988", call="988", text="988", body="",
                  source="https://988.ca/"),
         ]),
    dict(code="UK", name="United Kingdom", emergency="999",
         emergency_source="https://www.nhs.uk/nhs-services/mental-health-services/where-to-get-urgent-help-for-mental-health/",
         lines=[
             dict(label="Samaritans: call 116 123, free, any time", call="116123", text="", body="",
                  source="https://www.samaritans.org/how-we-can-help/contact-samaritan/"),
             dict(label="Shout: text SHOUT to 85258", call="", text="85258", body="SHOUT",
                  source="https://giveusashout.org/"),
         ]),
    dict(code="IE", name="Ireland", emergency="999 or 112",
         emergency_source="https://www.garda.ie/en/contact-us/",
         lines=[
             dict(label="Samaritans: call 116 123, free, any time", call="116123", text="", body="",
                  source="https://www.samaritans.org/ireland/samaritans-ireland/"),
             dict(label="Text HELLO to 50808, any time", call="", text="50808", body="HELLO",
                  source="https://www2.hse.ie/mental-health/services-support/supports-services/"),
         ]),
    dict(code="AU", name="Australia", emergency="000",
         emergency_source="https://www.lifeline.org.au/",
         lines=[
             dict(label="Lifeline: call 13 11 14", call="131114", text="", body="",
                  source="https://www.lifeline.org.au/"),
             dict(label="Lifeline: text 0477 13 11 14", call="", text="0477131114", body="",
                  source="https://www.lifeline.org.au/"),
         ]),
    dict(code="NZ", name="New Zealand", emergency="111",
         emergency_source="https://1737.org.nz/",
         lines=[
             dict(label="1737: call or text 1737, free, any time", call="1737", text="1737", body="",
                  source="https://1737.org.nz/"),
         ]),
]

FIND_A_HELPLINE = "https://findahelpline.com/"

# 💌 The pre-filled text the person can send FROM THEIR OWN PHONE to someone
# they choose (Ren's idea; Lumen's wording; Grok's "not part of the danger").
TRUSTED_TEXT = "I'm having a rough night and could use a human. Can you text or call me?"
