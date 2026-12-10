# 🌍 "Anywhere in the world" prompts (Ren, 2026-12-10 11:34: "the site is very US-centric").
#
# For a reader who doesn't code: same shape as prompts.py, but every prompt
# takes the person's COUNTRY (and region) and asks their LLM to find the
# laws, agencies and free help for THAT country. These prompts name no
# country's law unless Ace opened the official text on 2026-12-10; those
# few are listed under "checked" with their sources.

WORLD_CITATION_RULES = """RULES FOR LAWS AND CITATIONS (please follow these exactly):
1. For every law, regulation, rule, deadline or agency you mention, SEARCH THE WEB for it and give me a LINK to an official source: my country's government, legislation, court, regulator or ombudsman website, or the agency's own page. Put the link right next to the citation.
2. If a search shows that a citation, article number, deadline or name you used was wrong, FIX THE LETTER before you give it to me, and tell me what you changed.
3. Use the law of MY country (and my region, province or state, if the rules differ there). Never borrow another country's law as if it applied to me. If my country's law doesn't give me this right, say so plainly, and tell me what other routes exist (a complaint, an ombudsman, a regulator, an international treaty my country has signed).
4. If you can't search the web, say so clearly at the very top of your answer, and mark every citation UNVERIFIED so I know to check each one myself.
5. Never invent a law, a case, an article number or a deadline. If you aren't sure, say "I'm not sure" and tell me where to check."""

WORLD_OUTPUT_FORMAT = """WHAT TO GIVE ME, in this order:
1. The finished letter (or message), ready to send, in the language I asked for. Use clearly marked [placeholders] only for things I still need to fill in, like reference numbers.
2. A short checklist: what to attach, how to send it (I'd like proof of delivery when it matters), and every deadline, with dates if you can work them out. If you couldn't verify a deadline, say "confirm this deadline before you send" instead of guessing a number.
3. The list of every law or rule you cited, each with its link.
4. The free help in my country for this situation, with a link or phone number for each.
If something crucial is missing from what I told you, ask me before you write. If it's minor, write the letter and leave a [placeholder]."""

COUNTRY = dict(key="country", label="Your country", type="text", shared=True,
               hint="The country whose laws apply to you.")
REGION = dict(key="region", label="Region, province or state (optional)", type="text", shared=True,
              hint="Some countries have different rules in different regions.")
LANGUAGE = dict(key="language", label="Language for the letter (optional)", type="text", shared=True,
                hint="Example: English, Español, Deutsch. Leave empty for the language you write in.")
NAME = dict(key="name", label="Your name (optional)", type="text", shared=True,
            hint="You can leave this out and add it to the letter afterwards.")

BASICS = """- My name: {{name}}
- My country: {{country}}
- My region, province or state: {{region}}
- Language for the letter: {{language}}"""

# Free help, said generically: the LLM finds the real organisations for the country.
GENERIC_HELP = [
    "free legal aid or a free legal advice service in my country",
    "the national (or regional) ombudsman, if there is one for this kind of problem",
    "a disability rights organisation or disabled people's organisation in my country, if my disability is involved",
]

CRPD_CHECKED = ("The UN Convention on the Rights of Persons with Disabilities defines \"reasonable accommodation\" (Article 2). Whether and how it applies to you depends on your country's own laws.",
                "https://social.desa.un.org/issues/disability/crpd/article-2-definitions")

WORLD_PROMPTS = [
    # ------------------------------------------------------------------
    dict(
        id="world-education",
        emoji="🎓",
        title="Disability accommodations at school, college or university",
        short="Ask your school or university, in writing, for the support you or your child needs.",
        who="For disabled students (or their parents and carers) anywhere: extra time on exams, accessible materials, support staff, a different format, an assessment of needs.",
        fields=[
            NAME, COUNTRY, REGION, LANGUAGE,
            dict(key="school", label="School, college or university", type="text"),
            dict(key="level", label="Level of education", type="select",
                 options=["Primary or secondary school", "College, university or higher education",
                          "Vocational training", "Not sure"]),
            dict(key="needs", label="What's hard, and why", type="textarea",
                 hint="The barriers you face. You don't have to name a diagnosis unless you want to."),
            dict(key="ask", label="What you want to ask for", type="textarea",
                 hint="Your ideas. Your LLM will suggest more."),
            dict(key="so_far", label="What has happened so far", type="textarea"),
        ],
        body="""I need you to be my advocate. I want to ask a school, college or university, in writing, for disability accommodations or support, in a way that protects my rights in my country.

About me:
""" + BASICS + """
- School, college or university: {{school}}
- Level: {{level}}
- What's hard, and why: {{needs}}
- What I want to ask for: {{ask}}
- What has happened so far: {{so_far}}

What I want you to do:
1. Find the laws in my country (and region) that give disabled students a right to accommodations or support at this level of education, and the official guidance that explains them.
2. Tell me whether my country has ratified the UN Convention on the Rights of Persons with Disabilities, and whether that matters for my request.
3. Write my request letter to the right person or office (for example the school's special needs coordinator, or the university's disability service). Focus on the barriers and what would help, ask for a written answer by a reasonable date, and ask what assessment or evidence they need.
4. Suggest specific accommodations that fit my situation.
5. Tell me how to challenge a refusal in my country: an internal complaint or appeal, an education ombudsman or tribunal, an equality body, and any deadlines.""",
        free_help=GENERIC_HELP + [
            "a parents' advice service or student union advice service, if there is one",
            "my country's equality or human rights body, if it takes complaints about education",
        ],
        checked=[
            ("Article 24 of the UN Convention on the Rights of Persons with Disabilities says states parties shall ensure that \"reasonable accommodation of the individual's requirements is provided\" in education.",
             "https://social.desa.un.org/issues/disability/crpd/article-24-education"),
            CRPD_CHECKED,
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="world-work",
        emoji="💼",
        title="Disability accommodations at work",
        short="Ask your employer for the changes you need, in a way that protects you.",
        who="For disabled workers anywhere who need a change at work: hours, breaks, working from home, equipment, a quieter space, a different way of doing a task.",
        fields=[
            NAME, COUNTRY, REGION, LANGUAGE,
            dict(key="employer", label="Employer (and roughly how big)", type="text"),
            dict(key="job", label="Your job", type="text"),
            dict(key="limitations", label="What's hard at work, and why", type="textarea",
                 hint="You usually don't need to name a diagnosis in the first letter; your LLM will check what your country requires."),
            dict(key="ask", label="What you want to ask for", type="textarea"),
            dict(key="so_far", label="What has happened so far", type="textarea"),
        ],
        body="""I need you to be my advocate. I have a disability or health condition and I want to ask my employer for changes at work (in some countries called "reasonable accommodations" or "reasonable adjustments"), in writing, in a way that protects my rights.

About me:
""" + BASICS + """
- Employer: {{employer}}
- My job: {{job}}
- What's hard at work, and why: {{limitations}}
- What I want to ask for: {{ask}}
- What has happened so far: {{so_far}}

What I want you to do:
1. Find the laws in my country (and region) that require employers to make changes for disabled workers, which employers they cover, and the official guidance on them.
2. Write my request letter. Focus on what's hard and what would help, not medical detail. Ask for a written response by a reasonable date, and say I'm open to alternatives that work.
3. Suggest specific changes that fit my job and my limitations.
4. Tell me what medical information my employer may and may not ask for in my country.
5. Tell me how to protect myself: keeping copies, following up in writing, protection against being punished for asking, and the deadline to bring a complaint or claim to the right body in my country (a labour inspectorate, an equality body, an employment tribunal or court).""",
        free_help=GENERIC_HELP + [
            "a trade union, if I'm a member or could join one",
            "my country's equality or human rights body, or labour inspectorate",
        ],
        checked=[
            ("Article 27 of the UN Convention on the Rights of Persons with Disabilities says states parties shall \"ensure that reasonable accommodation is provided to persons with disabilities in the workplace.\"",
             "https://social.desa.un.org/issues/disability/crpd/article-27-work-and-employment"),
            CRPD_CHECKED,
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="world-fix-record",
        emoji="✏️",
        title="Correct a wrong entry in your medical record",
        short="A diagnosis, allergy, history or note about you is wrong. Ask for it to be fixed.",
        who="For anyone whose medical record contains something wrong or missing: a diagnosis you don't have, a wrong medication or allergy, a history that never happened, or a note that misdescribes you. Wrong records follow you to every new doctor.",
        fields=[
            NAME, COUNTRY, REGION, LANGUAGE,
            dict(key="holder", label="Who holds the record", type="text",
                 hint="Example: my GP practice, a hospital, a clinic, an insurer."),
            dict(key="wrong", label="What's wrong in the record", type="textarea",
                 hint="Quote it exactly if you can, with the date of the entry."),
            dict(key="correct", label="What it should say instead, and how you know", type="textarea",
                 hint="Test results, letters from other doctors, or other evidence."),
            dict(key="harm", label="How the error affects you", type="textarea",
                 hint="Example: doctors won't prescribe what I need because of it."),
            dict(key="so_far", label="What you've already tried", type="textarea"),
        ],
        body="""I need you to be my advocate. My medical record has something wrong (or missing) in it, and I want it corrected, or if they won't correct it, I want my own statement added to the record.

About me:
""" + BASICS + """
- Who holds the record: {{holder}}
- What's wrong: {{wrong}}
- What it should say, and my evidence: {{correct}}
- How the error affects me: {{harm}}
- What I've already tried: {{so_far}}

What I want you to do:
1. Find the law in my country (and region) that gives me the right to have inaccurate or incomplete personal or health information corrected. For example: in the European Union, the GDPR gives people a right to rectification; in the United Kingdom, the UK GDPR has the right to rectification as Article 16. Use whatever law applies in MY country, and check it.
2. Tell me the time limit the record holder has to answer, and what they must do if they refuse (for example, tell me why and how to complain).
3. Write my correction request: quote the wrong entry, say what's wrong with it, give the correct information and my evidence, and ask for written confirmation that it has been corrected, including in any copies they have shared.
4. If clinical opinions can't be "corrected" in my country, ask instead that my own statement disagreeing with the entry be added to my record, and that it be shared wherever the original entry goes.
5. Tell me how to complain if they refuse or don't answer: the data protection authority, a health ombudsman, or a professional regulator in my country.""",
        free_help=GENERIC_HELP + [
            "my country's data protection authority (or privacy commissioner)",
            "a patient advice or patient rights service, if my country has one",
        ],
        checked=[
            ("Under the UK GDPR, Article 16 (right to rectification): \"The data subject shall have the right to obtain from the controller without undue delay the rectification of inaccurate personal data concerning him or her.\"",
             "https://www.legislation.gov.uk/eur/2016/679/article/16"),
            ("The European Data Protection Board lists the right to rectification among the rights people have under the EU's GDPR, and tells organisations to answer requests within one month.",
             "https://www.edpb.europa.eu/sme-data-protection-guide/respect-individuals-rights_en"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="world-get-records",
        emoji="📂",
        title="Get a copy of your own records or personal data",
        short="Medical records, a benefits file, what a company holds about you. Ask for all of it.",
        who="For anyone who needs their own records: medical notes for a second opinion or an appeal, the file a benefits agency used to decide about you, or what a company or employer holds about you.",
        fields=[
            NAME, COUNTRY, REGION, LANGUAGE,
            dict(key="holder", label="Who holds the records", type="text",
                 hint="Example: a hospital, a benefits agency, an insurer, my employer."),
            dict(key="what", label="What you want", type="textarea",
                 hint="Example: all my medical records from 2019 to now, including test results and doctors' notes."),
            dict(key="why", label="Why you need them (optional)", type="textarea",
                 hint="In many countries you don't have to give a reason. It can help speed things up."),
            dict(key="format", label="Format you want", type="select",
                 options=["Electronic copy (email or download)", "Paper copy", "Either is fine"]),
        ],
        body="""I need you to be my advocate. I want a copy of my own records or personal data, and I want to ask in the way that gives me the strongest rights in my country.

About me:
""" + BASICS + """
- Who holds the records: {{holder}}
- What I want: {{what}}
- Why I need them: {{why}}
- Format I want: {{format}}

What I want you to do:
1. Find the law in my country (and region) that gives me the right to see and get a copy of my own records or personal data from this kind of organisation. For example: in the European Union, the GDPR gives people a right of access; in the United Kingdom, the UK GDPR has the right of access as Article 15. Health records or government files may have their own separate law in my country; check that too.
2. Tell me the time limit they have to answer, whether they can charge a fee, and what they may hold back.
3. Write my request so it is clear and complete: who I am, exactly what I want (including notes, test results, letters, and information about who my data was shared with, if the law gives me that), the format I want, and a request for written confirmation if anything is withheld and why.
4. Tell me what proof of identity they can reasonably ask for.
5. Tell me how to complain if they refuse, overcharge or don't answer in time.""",
        free_help=GENERIC_HELP + [
            "my country's data protection authority (or privacy or information commissioner)",
        ],
        checked=[
            ("Under the UK GDPR, Article 15 (right of access) gives a person the right to confirmation of whether their personal data is being processed and, where it is, access to it.",
             "https://www.legislation.gov.uk/eur/2016/679/article/15"),
            ("The European Data Protection Board lists the right of access among the rights people have under the EU's GDPR, and tells organisations to answer requests within one month.",
             "https://www.edpb.europa.eu/sme-data-protection-guide/respect-individuals-rights_en"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="world-health-refusal",
        emoji="🩺",
        title="Appeal a refusal by a health insurer or public health system",
        short="A treatment, medicine, device or referral was refused. Appeal it.",
        who="For anyone refused a treatment, medicine, device, referral or reimbursement, whether by a private insurer, a health fund, or the public health system.",
        fields=[
            NAME, COUNTRY, REGION, LANGUAGE,
            dict(key="who_refused", label="Who refused", type="text",
                 hint="Example: my health insurer, the national health service, a regional health authority."),
            dict(key="coverage", label="Type of coverage", type="select",
                 options=["Public health system", "Statutory or mandatory health insurance",
                          "Private health insurance", "Employer health plan", "Not sure"]),
            dict(key="refused", label="What was refused", type="text"),
            dict(key="diagnosis", label="Your diagnosis or condition", type="text"),
            dict(key="history", label="Your relevant history", type="textarea",
                 hint="What you've tried, for how long, and what happened."),
            dict(key="reason", label="The reason they gave", type="textarea",
                 hint="Copy the exact words from the letter if you can."),
            dict(key="refusal_date", label="Date of the refusal", type="text"),
        ],
        body="""I need you to be my advocate. A health insurer or health system refused something I need, and I want to challenge it.

About me:
""" + BASICS + """
- Who refused: {{who_refused}}
- Type of coverage: {{coverage}}
- What was refused: {{refused}}
- My diagnosis: {{diagnosis}}
- My relevant history: {{history}}
- The reason they gave: {{reason}}
- Date of the refusal: {{refusal_date}}

What I want you to do:
1. Work out which appeal or complaint process applies to my coverage in my country (and region). If I said "Not sure," FIRST tell me how to find out (what to look for in my letter, card or policy, and who to ask), and write the appeal only after that. If my coverage type can't be confirmed, don't put any deadline number in the letter; tell me to confirm it before sending.
2. Answer their reason directly, point by point, using my history and published clinical guidelines.
3. Ask for the rules, criteria or policy wording they used, and a copy of my file.
4. If waiting could seriously harm my health, tell me how to ask for an urgent decision in my country.
5. Tell me my deadline (once my coverage is confirmed), and the next step if they say no again: an independent review, an ombudsman, a tribunal or court, or a regulator.""",
        free_help=GENERIC_HELP + [
            "a patient advice, patient rights or health complaints service",
            "the insurance or health ombudsman, or the insurance regulator, in my country",
        ],
        checked=[],
    ),
    # ------------------------------------------------------------------
    dict(
        id="world-bill-debt",
        emoji="📬",
        title="Dispute a bill, or a debt collector",
        short="A bill looks wrong, or a debt collector is chasing you. Ask for proof first.",
        who="For anyone facing a bill they think is wrong, or a debt collector chasing a debt they don't recognise, think is the wrong amount, already paid, or too old.",
        fields=[
            NAME, COUNTRY, REGION, LANGUAGE,
            dict(key="who", label="Who is asking for money", type="text",
                 hint="The company, collector, or original creditor."),
            dict(key="amount", label="Amount they say you owe", type="text"),
            dict(key="what_for", label="What it's for, if you know", type="text"),
            dict(key="problem", label="What's wrong", type="select",
                 options=["I don't recognise it", "The amount is wrong", "I already paid it",
                          "I think it's too old to collect", "I think it's fraud or identity theft",
                          "I just want proof before I do anything"]),
            dict(key="details", label="Details and dates", type="textarea"),
        ],
        body="""I need you to be my advocate. Someone is asking me for money that I dispute, and I want them to prove it in writing before I do anything. I don't want to admit the debt is mine or promise to pay.

About me:
""" + BASICS + """
- Who is asking for money: {{who}}
- Amount: {{amount}}
- What it's for: {{what_for}}
- What's wrong: {{problem}}
- Details and dates: {{details}}

What I want you to do:
1. Find the rules in my country (and region) on debt collection and disputed bills: what collectors may and may not do, what proof I can ask for, and any regulator or code of practice they must follow.
2. Check the limitation period (the time limit for collecting a debt) in my country for this kind of debt, and warn me if paying something or admitting the debt in writing could restart it.
3. Write a dispute letter asking for proof: the original agreement or bill, a breakdown of the amount, and proof they have the right to collect. Ask them to pause collection while it's checked. Don't admit the debt or promise to pay.
4. If it's on my credit file, tell me how to dispute it with the credit reference agencies in my country.
5. If it might be fraud, tell me the steps to report it.
6. Tell me how to complain if they ignore me or break the rules.""",
        free_help=GENERIC_HELP + [
            "a free debt advice charity or service in my country",
            "the financial ombudsman or consumer protection authority in my country",
        ],
        checked=[],
    ),
    # ------------------------------------------------------------------
    dict(
        id="world-housing",
        emoji="🔧",
        title="Get repairs from a landlord, or fix a tenancy problem",
        short="Repairs, mould, no heating, a deposit, or a threat to evict. Put it in writing, safely.",
        who="For renters anywhere with a repair problem, a deposit dispute, or a landlord who is threatening them.",
        fields=[
            NAME, COUNTRY, REGION, LANGUAGE,
            dict(key="city", label="City or town", type="text",
                 hint="Local rules can matter."),
            dict(key="housing", label="Type of housing", type="select",
                 options=["Private rental", "Social or public housing", "Housing from my employer",
                          "Room in a shared home", "Not sure"]),
            dict(key="problem", label="What's wrong", type="textarea"),
            dict(key="since", label="Since when, and how you've reported it", type="textarea"),
            dict(key="impact", label="How it affects your health or safety", type="textarea",
                 hint="Include any disability-related needs."),
        ],
        body="""I need you to be my advocate. I rent my home and have a problem with my landlord, and I want to deal with it in writing in a way that protects me.

About me:
""" + BASICS + """
- City or town: {{city}}
- Type of housing: {{housing}}
- What's wrong: {{problem}}
- Since when, and how I've reported it: {{since}}
- How it affects my health or safety: {{impact}}

What I want you to do:
1. Find the law in my country (and region or city) on the landlord's duties for repairs and safe housing, and my rights as a tenant.
2. Write a dated letter describing the problem, when it started and when I reported it, citing the rules that apply, and asking for it to be fixed by a reasonable date.
3. Tell me the safe next steps if they don't act: a local council or housing inspection, a housing ombudsman or tribunal, and free advice.
4. IMPORTANT: only suggest withholding rent, paying for repairs and deducting the cost, or any other self-help step if you have VERIFIED that my country (and region) allows it, and you can list every condition I must meet first, with a link to the law. If you can't verify it, don't suggest it. Warn me plainly that stopping or reducing rent without following the exact rules can lead to eviction.
5. Tell me what protection I have against being evicted or punished for complaining.
6. Tell me how to document the problem: dated photos, copies of messages, proof of delivery.""",
        free_help=GENERIC_HELP + [
            "a tenants' union or tenant advice service",
            "my local council or municipality's housing or environmental health department",
        ],
        checked=[],
    ),
    # ------------------------------------------------------------------
    dict(
        id="world-benefits",
        emoji="🏛️",
        title="Appeal a disability benefits decision",
        short="Your disability benefit was refused, cut or stopped. Ask for it to be looked at again.",
        who="For anyone refused a disability benefit or allowance, or whose payment was reduced or stopped.",
        fields=[
            NAME, COUNTRY, REGION, LANGUAGE,
            dict(key="benefit", label="Which benefit", type="text",
                 hint="Use the name on your letter."),
            dict(key="agency", label="Agency that decided", type="text"),
            dict(key="decision", label="What they decided", type="select",
                 options=["Refused my claim", "Reduced my payment", "Stopped my payment",
                          "Asked me to pay money back", "Something else"]),
            dict(key="decision_date", label="Date on the decision letter", type="text"),
            dict(key="reason", label="The reason they gave", type="textarea"),
            dict(key="daily_life", label="How your disability affects daily life and work", type="textarea",
                 hint="Your worst days and your typical days. Specific examples help most."),
            dict(key="evidence", label="Evidence you have or could get", type="textarea",
                 hint="Doctors' letters, reports, statements from people who know you."),
        ],
        body="""I need you to be my advocate. A disability benefits agency made a decision I disagree with, and I want to challenge it.

About me:
""" + BASICS + """
- Benefit: {{benefit}}
- Agency: {{agency}}
- What they decided: {{decision}}
- Date on the decision letter: {{decision_date}}
- Their reason: {{reason}}
- How my disability affects daily life and work: {{daily_life}}
- My evidence: {{evidence}}

What I want you to do:
1. Find the appeal process for this benefit in my country (and region): any first step like asking the agency to look again (in some countries this is required before an appeal), then the appeal to a tribunal or court.
2. Tell me every deadline from the date on my letter, and what to do if I've missed one. If you can't verify a deadline, say "confirm this deadline" instead of guessing.
3. Ask whether my payments can continue while I appeal, and how.
4. Write my request or appeal: answer their reason point by point, describe how my disability affects my daily life in concrete examples that match the criteria for this benefit, and list my evidence.
5. Tell me what extra evidence would help most and how to ask my doctors for it.
6. Ask for a copy of the file and the assessment report they used.""",
        free_help=GENERIC_HELP + [
            "a free welfare rights or benefits advice service in my country",
        ],
        checked=[],
    ),
]
