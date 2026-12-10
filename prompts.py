# 🛡️ The prompts. This file is the heart of the site.
#
# For a reader who doesn't code: each prompt below is one "recipe" card.
#   - "fields" are the blanks a person fills in. Each has a key (a short
#     nickname), a label (what the person sees), and sometimes a hint.
#   - "body" is the prompt itself. Wherever it says {{state}} or {{insurer}},
#     the site swaps in what the person typed, or shows [YOUR STATE] style
#     blanks if they left it empty.
#   - "free_help" is the list of free places to get help. It is added to the
#     prompt automatically, along with the citation rules (see CITATION_RULES).
#   - "checked" is a short list of facts the PAGE itself states, each with
#     the official source Ace opened on 2026-12-10 to verify it. If a fact
#     isn't in a "checked" list, the page doesn't state it as fact: the
#     prompt asks the LLM to look that up instead.
#
# Fields marked shared=True (name, state) are remembered across every prompt
# on this device, so you only type your state once.

CHECKED_ON = "2026-12-10"

# ✅ Ren's rule (12/10): every prompt asks the LLM to search for and link their
# sources, and fix their own letter if a search shows a mistake. That fixes
# the mistake in the moment, instead of hoping a tired person checks later.
CITATION_RULES = """RULES FOR LAWS AND CITATIONS (please follow these exactly):
1. For every law, regulation, rule, deadline or agency you mention, SEARCH THE WEB for it and give me a LINK to an official source: a .gov website, the official text of the statute or regulation, or the agency's own page. Put the link right next to the citation.
2. If a search shows that a citation, section number, deadline or name you used was wrong, FIX THE LETTER before you give it to me, and tell me what you changed.
3. If a rule is different from state to state, or depends on my type of plan or program, say so, and look up the version that applies to me.
4. If you can't search the web, say so clearly at the very top of your answer, and mark every citation UNVERIFIED so I know to check each one myself.
5. Never invent a law, a case, a section number or a deadline. If you aren't sure, say "I'm not sure" and tell me where to check."""

OUTPUT_FORMAT = """WHAT TO GIVE ME, in this order:
1. The finished letter (or message), ready to send. Use clearly marked [placeholders] only for things I still need to fill in, like account numbers.
2. A short checklist: what to attach, how to send it (I'd like proof of delivery when it matters), and every deadline, with dates if you can work them out.
3. The list of every law or rule you cited, each with its link.
4. The free help I listed below, with a link or phone number for each one in my state.
If something crucial is missing from what I told you, ask me before you write. If it's minor, write the letter and leave a [placeholder]."""

US_STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia",
    "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
    "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire",
    "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota",
    "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
    "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont",
    "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming",
    "Puerto Rico", "U.S. Virgin Islands", "Guam", "American Samoa",
    "Northern Mariana Islands",
]

# 🧩 Fields that show up on many prompts. Defined once, reused.
STATE = dict(key="state", label="Your state or territory", type="select",
             options=US_STATES, shared=True,
             hint="Many rules depend on where you live.")
NAME = dict(key="name", label="Your name (optional)", type="text", shared=True,
            hint="You can leave this out and add it to the letter afterwards.")

PLAN_TYPES = [
    "An employer plan that buys insurance from an insurance company (fully insured)",
    "An employer plan that pays claims itself (self-funded, covered by ERISA)",
    "A Marketplace / ACA plan I bought myself",
    "Original Medicare",
    "Medicare Advantage",
    "Medicare Part D (drug plan)",
    "Medicaid or CHIP",
    "A government employer plan (federal, state, or local)",
    "I'm not sure",
]
PLAN = dict(key="plan_type", label="Type of coverage", type="select",
            options=PLAN_TYPES,
            hint="Not sure? Pick \"I'm not sure\". The prompt asks your LLM to help you find out.")

PROMPTS = [
    # ------------------------------------------------------------------
    dict(
        id="insurance-denial",
        emoji="🩺",
        title="Insurance denied something, or prior authorization was refused",
        short="A drug, device, test or treatment was denied. Write a strong appeal.",
        who="For when an insurer or a pharmacy benefit manager (PBM) says no to something your doctor ordered: a medication, a device like a continuous glucose monitor (CGM), a scan, a surgery, therapy.",
        fields=[
            NAME, STATE, PLAN,
            dict(key="insurer", label="Insurance company or PBM that denied it",
                 type="text", hint="The company name on the denial letter."),
            dict(key="denied_item", label="What was denied",
                 type="text", hint="Example: a continuous glucose monitor (CGM) and sensors."),
            dict(key="diagnosis", label="Your diagnosis or condition", type="text"),
            dict(key="history", label="Your relevant history", type="textarea",
                 hint="What you've already tried, for how long, and what happened. Lab results or events that matter."),
            dict(key="why_needed", label="Why you need it, and what happens without it",
                 type="textarea"),
            dict(key="denial_reason", label="The reason they gave",
                 type="textarea", hint="Copy the exact words from the denial letter if you can."),
            dict(key="denial_date", label="Date on the denial letter", type="text"),
            dict(key="doctor", label="Your doctor's support", type="textarea",
                 hint="Example: my endocrinologist will write a letter of medical necessity."),
        ],
        body="""I need you to be my advocate. My health coverage denied something I need, and I want to appeal. Write me a strong, specific appeal using every rule that applies to my situation.

About me and the denial:
- My name: {{name}}
- My state: {{state}}
- My type of coverage: {{plan_type}}
- Insurance company or pharmacy benefit manager (PBM): {{insurer}}
- What was denied: {{denied_item}}
- My diagnosis: {{diagnosis}}
- My relevant history: {{history}}
- Why I need it, and what happens without it: {{why_needed}}
- The reason they gave: {{denial_reason}}
- Date on the denial letter: {{denial_date}}
- My doctor's support: {{doctor}}

What I want you to do:
1. Work out which appeal rules apply to my coverage. They are different for self-funded employer plans (ERISA and U.S. Department of Labor rules), fully insured and Marketplace plans (the Affordable Care Act plus my state's insurance laws), Medicare, Medicare Advantage, Part D, Medicaid, and government employer plans. The deadline and the appeal path depend on which one I have, and a late appeal is usually final.
   IF I SAID "I'M NOT SURE": do NOT start with a finished appeal. First, help me find out my coverage type: tell me exactly what to look for on my insurance card, my denial letter and my plan documents (for example the words "self-funded," "ERISA," a Marketplace plan name, "Medicare Advantage," "Part D," or my state's Medicaid program name), and who I can call to ask (the member services number on my card, my employer's HR or benefits office, or a free helper listed below). Write the appeal only after that. If my coverage type still can't be confirmed, the letter must NOT contain any deadline number or name a specific appeal process. Instead, put this at the top of my checklist: "Your deadline depends on your plan type. Confirm it with your plan documents or a free helper before you send this."
2. Answer their reason for the denial directly, point by point. If they said "not medically necessary," show why it is, using my history and the published clinical guidelines or coverage criteria for this item. If they said "experimental," "out of network," "step therapy," "quantity limit" or "not on the formulary," address that exact reason, including any exception process I can use.
3. Ask for everything I'm entitled to request: the specific plan provision and clinical criteria they relied on, a copy of my claim file, and review by a clinician in the right specialty if the rules give me that.
4. If waiting could seriously harm my health, tell me how to ask for an expedited (urgent) appeal, and include that request.
5. Once my coverage type is confirmed, tell me my deadline to file this appeal, and what my next step is if they say no again (for example, an external review or the next Medicare or Medicaid appeal level).
6. If it would help, give me a short outline my doctor can use for a letter of medical necessity.

Tone: firm, factual and polite. Easy for a busy reviewer to say yes to.""",
        free_help=[
            "my state's department of insurance (its consumer help line or complaint process)",
            "my state's health insurance Consumer Assistance Program, if my state has one",
            "my State Health Insurance Assistance Program (SHIP), if I have Medicare",
            "the U.S. Department of Labor's Employee Benefits Security Administration (EBSA), if my plan is a self-funded employer plan",
            "free legal aid near me",
            "my state's Protection & Advocacy organization, if I have a disability",
        ],
        checked=[
            ("For Marketplace and many other ACA-covered plans, HealthCare.gov says you must file an internal appeal within 180 days of the denial notice, and that a state Consumer Assistance Program can file an appeal for you.",
             "https://www.healthcare.gov/appeal-insurance-company-decision/internal-appeals/"),
            ("Self-funded employer plans follow the federal ERISA claims rules.",
             "https://www.ecfr.gov/current/title-29/section-2560.503-1"),
            ("Medicare has its own appeal levels.",
             "https://www.medicare.gov/providers-services/claims-appeals-complaints/appeals"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="external-review",
        emoji="⚖️",
        title="Ask for an independent external review after a final denial",
        short="Your internal appeal was denied. Ask someone outside the insurer to decide.",
        who="For when you already appealed to the insurer and they said no again. An external review sends the decision to an independent reviewer instead.",
        fields=[
            NAME, STATE, PLAN,
            dict(key="insurer", label="Insurance company", type="text"),
            dict(key="denied_item", label="What was denied", type="text"),
            dict(key="final_date", label="Date on the final denial letter", type="text"),
            dict(key="denial_reason", label="The reason in the final denial", type="textarea"),
            dict(key="arguments", label="Why you think they're wrong", type="textarea",
                 hint="Your main points and any evidence: doctor letters, test results, guidelines."),
            dict(key="urgent", label="Is this urgent for your health?", type="select",
                 options=["No", "Yes, waiting could seriously harm my health", "I'm not sure"]),
        ],
        body="""I need you to be my advocate. My health coverage gave me a final denial after my internal appeal, and I want an independent external review.

About me and the denial:
- My name: {{name}}
- My state: {{state}}
- My type of coverage: {{plan_type}}
- Insurance company: {{insurer}}
- What was denied: {{denied_item}}
- Date on the final denial letter: {{final_date}}
- Their reason: {{denial_reason}}
- Why I think they're wrong: {{arguments}}
- Is it urgent: {{urgent}}

What I want you to do:
1. First establish which process applies to me, before writing anything. If my coverage type is "I'm not sure" or unclear, start by telling me what to look for on my card, denial letter and plan documents to find out, and write the request only after that. If it still can't be confirmed, don't put any deadline number in the request; tell me to confirm the deadline with my plan documents or a free helper before sending. Then tell me whether I can get an external review, and which process applies: my state's external review process, the federal process run by the U.S. Department of Health and Human Services, or my employer plan's process. Medicare, Medicare Advantage, Part D and Medicaid use different appeal systems (Medicaid has state fair hearings); if one of those is my coverage, tell me the right next level instead and write for that.
2. Once the process is confirmed, tell me my exact deadline to file, and how to file (form, website, mail, or phone).
3. If this is urgent, explain how to ask for an expedited external review and include that request.
4. Write the external review request, with a one-page summary of why the denial should be overturned that an independent reviewer can read quickly, using my evidence and published clinical guidelines.
5. List the documents I should include.""",
        free_help=[
            "my state's department of insurance",
            "my state's health insurance Consumer Assistance Program, if my state has one",
            "my State Health Insurance Assistance Program (SHIP), if I have Medicare",
            "the U.S. Department of Labor's Employee Benefits Security Administration (EBSA), if my plan is a self-funded employer plan",
            "free legal aid near me",
        ],
        checked=[
            ("HealthCare.gov says you must file a written external review request within 4 months of the final denial notice, and that expedited reviews are decided no later than 72 hours after the request (standard ones within 45 days).",
             "https://www.healthcare.gov/appeal-insurance-company-decision/external-review/"),
            ("The federal rule for external review is 45 CFR 147.136.",
             "https://www.ecfr.gov/current/title-45/section-147.136"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="itemized-bill",
        emoji="🧾",
        title="Get an itemized medical bill and dispute billing errors",
        short="A hospital or clinic bill looks wrong or too high. Get every line, then fight it.",
        who="For any medical bill you don't understand or don't trust. The first step is always the itemized bill: every charge, line by line, with its billing code.",
        fields=[
            NAME, STATE,
            dict(key="provider", label="Hospital, clinic or doctor's office", type="text"),
            dict(key="dates", label="Date(s) of service", type="text"),
            dict(key="amount", label="Amount they say you owe", type="text"),
            dict(key="insurance", label="How was this billed?", type="select",
                 options=["Through my insurance", "I'm uninsured or paying myself (self-pay)",
                          "Medicare", "Medicaid", "I'm not sure"]),
            dict(key="concerns", label="What looks wrong", type="textarea",
                 hint="Example: charged twice for the same test, billed for a medicine I never got, the total is much higher than I was told."),
            dict(key="income_help", label="Do you want to ask about financial assistance (charity care)?",
                 type="select", options=["Yes", "No", "Not sure, tell me if I might qualify"]),
        ],
        body="""I need you to be my advocate. I have a medical bill I think is wrong or too high, and I want to see every charge and dispute the errors.

About the bill:
- My name: {{name}}
- My state: {{state}}
- Hospital, clinic or office: {{provider}}
- Date(s) of service: {{dates}}
- Amount they say I owe: {{amount}}
- How it was billed: {{insurance}}
- What looks wrong: {{concerns}}
- Ask about financial assistance: {{income_help}}

What I want you to do:
1. Write a letter asking for a fully itemized bill: every charge with its date, its billing code (CPT, HCPCS or revenue code) and its price. Also ask for my billing records and medical records for these dates under my HIPAA right of access.
2. Ask them to put the account on hold (no collections and no credit reporting) while my dispute and records request are open, and to confirm that in writing.
3. Give me a checklist for reading the itemized bill myself: duplicate charges, charges for things I didn't receive, "upcoding," "unbundling," and charges that don't match my records or my insurer's Explanation of Benefits.
4. If I'm insured, explain how to compare the bill to my Explanation of Benefits and when to involve my insurer.
5. If I asked about financial assistance: tell me whether this hospital is likely to be a nonprofit that must have a written financial assistance policy under federal tax rules, how to ask for that policy and the application, and whether my state has its own charity care or medical debt protections.
6. If I was uninsured or self-pay, check whether I had a right to a good faith estimate under the No Surprises Act, and whether I can use the federal dispute process.""",
        free_help=[
            "the hospital's own financial assistance (charity care) office",
            "my state's attorney general consumer protection office",
            "my state's department of insurance, if my insurer is involved",
            "the federal No Surprises Help Desk, if this is a surprise bill or I was uninsured",
            "free legal aid near me",
        ],
        checked=[
            ("Under HIPAA, your \"designated record set\" includes the billing records a provider keeps about you, and a covered entity generally has to act on an access request within 30 days (with one possible 30-day extension).",
             "https://www.ecfr.gov/current/title-45/section-164.524"),
            ("The definition that includes billing records is in 45 CFR 164.501.",
             "https://www.ecfr.gov/current/title-45/section-164.501"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="surprise-bill",
        emoji="🚑",
        title="Fight a surprise medical bill (No Surprises Act)",
        short="An out-of-network bill you couldn't avoid, or a bill far above your estimate.",
        who="For emergency care, for out-of-network doctors at an in-network hospital, for air ambulances, and for people who were uninsured or self-pay and got a bill far above their good faith estimate.",
        fields=[
            NAME, STATE,
            dict(key="coverage", label="Your coverage", type="select",
                 options=["I have insurance", "I was uninsured or paying myself (self-pay)",
                          "Medicare", "Medicaid", "I'm not sure"]),
            dict(key="what_happened", label="What happened", type="textarea",
                 hint="Example: I went to an in-network ER, and the ER doctor billed me as out-of-network."),
            dict(key="provider", label="Who sent the bill", type="text"),
            dict(key="amount", label="Amount billed", type="text"),
            dict(key="expected", label="What you expected to pay, if you know",
                 type="text", hint="Your in-network cost share, or your good faith estimate."),
            dict(key="dates", label="Date(s) of service", type="text"),
        ],
        body="""I need you to be my advocate. I got a medical bill I think is a surprise bill, and I want to use the No Surprises Act and any state law that protects me.

What happened:
- My name: {{name}}
- My state: {{state}}
- My coverage: {{coverage}}
- What happened: {{what_happened}}
- Who sent the bill: {{provider}}
- Amount billed: {{amount}}
- What I expected to pay: {{expected}}
- Date(s) of service: {{dates}}

What I want you to do:
1. Tell me whether the federal No Surprises Act protects me in this situation, and which part: emergency care, non-emergency care from out-of-network providers at an in-network facility, air ambulance, or the good faith estimate rules for people who are uninsured or self-pay. Check whether my state has its own surprise-billing law that adds protection, and check how ground ambulance bills are handled where I live.
2. If I'm protected, write a letter to the provider (and a second one to my insurer, if I have insurance) saying the bill violates these protections, stating what I should owe instead, and asking them to correct it and hold collections while it's resolved.
3. If I was uninsured or self-pay, tell me whether I can use the federal patient-provider dispute resolution process, what I need for it, and the deadline.
4. Tell me how to file a complaint with the federal No Surprises Help Desk and with my state, and what to say.""",
        free_help=[
            "the federal No Surprises Help Desk (CMS)",
            "my state's department of insurance",
            "my state's attorney general consumer protection office",
            "free legal aid near me",
        ],
        checked=[
            ("The federal No Surprises Help Desk is 1-800-985-3059, and CMS has a medical bill rights page with a complaint form.",
             "https://www.cms.gov/medical-bill-rights"),
            ("CMS says you need a good faith estimate to dispute a bill as an uninsured or self-pay patient, and that a provider must give one within 3 business days when you ask before scheduling.",
             "https://www.cms.gov/medical-bill-rights/help/guides/good-faith-estimate"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="ada-work",
        emoji="💼",
        title="Ask for a workplace accommodation (ADA)",
        short="Ask your employer, in writing, for what you need to do your job.",
        who="For anyone with a disability or health condition who needs a change at work: schedule, breaks, remote work, equipment, a quieter space, leave, a different way of doing a task.",
        fields=[
            NAME, STATE,
            dict(key="employer", label="Employer (and roughly how many employees, if you know)", type="text"),
            dict(key="job", label="Your job", type="text"),
            dict(key="limitations", label="What's hard for you at work, and why",
                 type="textarea", hint="Describe the limitation. You usually don't have to name a diagnosis in the first letter; the prompt asks your LLM to check what you need to share."),
            dict(key="ask", label="What you want to ask for", type="textarea",
                 hint="Your ideas. Your LLM will suggest more."),
            dict(key="so_far", label="What has happened so far", type="textarea",
                 hint="Example: I asked my manager out loud in March and nothing happened."),
        ],
        body="""I need you to be my advocate. I have a disability or health condition and I want to ask my employer for a reasonable accommodation, in writing, in a way that protects my rights.

About me and my job:
- My name: {{name}}
- My state: {{state}}
- My employer: {{employer}}
- My job: {{job}}
- What's hard for me at work, and why: {{limitations}}
- What I want to ask for: {{ask}}
- What has happened so far: {{so_far}}

What I want you to do:
1. Tell me whether the Americans with Disabilities Act (ADA) covers my employer (it depends on employer size), and whether my state has a disability law that covers more employers or gives me more protection. If I work for the federal government, use the right federal law instead.
2. Write my accommodation request letter. Focus on my limitations and what would help, not on medical detail. Ask to start the "interactive process," ask for a written response by a reasonable date, and say I'm open to alternatives that work.
3. Suggest specific accommodations for my limitations, using the Job Accommodation Network (JAN) as a source.
4. Tell me what medical information my employer is and isn't allowed to ask for, and how to keep it to what's needed.
5. Tell me how to protect myself: keeping copies, following up in writing, what counts as retaliation, and the deadline to file a charge with the EEOC or my state agency if this goes badly (the deadline differs by state).""",
        free_help=[
            "the Job Accommodation Network (JAN), free and confidential",
            "the U.S. Equal Employment Opportunity Commission (EEOC)",
            "my state's civil rights or fair employment agency",
            "my state's Protection & Advocacy organization",
            "free legal aid near me",
        ],
        checked=[
            ("Under the ADA rules, it is unlawful for a covered employer not to make reasonable accommodation for a qualified employee or applicant with a disability, unless it would be an undue hardship.",
             "https://www.ecfr.gov/current/title-29/section-1630.9"),
            ("JAN describes itself as a free, expert and confidential source of guidance on workplace accommodations.",
             "https://askjan.org/"),
            ("How to file a charge with the EEOC.",
             "https://www.eeoc.gov/how-file-charge-employment-discrimination"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="school-iep-504",
        emoji="🎒",
        title="Ask a school for an evaluation, an IEP, or a 504 plan",
        short="Put your request in writing so the legal timelines start.",
        who="For parents and guardians of a student who needs support at a public school, and for adult students speaking for themselves.",
        fields=[
            NAME, STATE,
            dict(key="student", label="Student's first name (optional)", type="text"),
            dict(key="grade", label="Grade", type="text"),
            dict(key="school", label="School and district", type="text"),
            dict(key="concerns", label="What the student is struggling with", type="textarea",
                 hint="Any diagnosis, and what you see at home and school."),
            dict(key="ask", label="What you're asking for", type="select",
                 options=["A full evaluation for special education (IDEA)",
                          "A 504 plan",
                          "An IEP meeting to change the current IEP",
                          "An independent educational evaluation (IEE), because I disagree with the school's evaluation",
                          "I'm not sure which one I need"]),
            dict(key="so_far", label="What the school has said or done so far", type="textarea"),
        ],
        body="""I need you to be my advocate. I want to ask my public school, in writing, for the support my student needs, in a way that starts the legal timelines and protects our rights.

About the student:
- My name: {{name}}
- My state: {{state}}
- Student: {{student}}
- Grade: {{grade}}
- School and district: {{school}}
- What the student is struggling with: {{concerns}}
- What I'm asking for: {{ask}}
- What the school has said or done so far: {{so_far}}

What I want you to do:
1. If I'm not sure what I need, explain the difference between an IEP (under the Individuals with Disabilities Education Act, IDEA) and a 504 plan (under Section 504 of the Rehabilitation Act) in plain language, and suggest which to ask for. Asking for a full evaluation usually covers both.
2. Write my request letter, dated, to the right person (usually the principal and the district's special education director). Ask for a full evaluation in all areas of suspected disability, or for the meeting or plan I chose, and ask for a written response.
3. Tell me my state's timelines: how long the school has to respond, to get my consent, to evaluate, and to hold the meeting.
4. Tell me what "prior written notice" is and ask for it if the school says no.
5. If I disagree with the school's evaluation, explain my right to an independent educational evaluation at public expense and include that request.
6. Tell me what to do if the school delays or refuses: state complaint, mediation, due process, and an Office for Civil Rights complaint for 504 issues.""",
        free_help=[
            "my state's Parent Training and Information Center (Parent Center)",
            "my state's Protection & Advocacy organization",
            "the U.S. Department of Education Office for Civil Rights, for 504 and disability discrimination",
            "my state department of education's special education complaint process",
            "my state education agency's dispute resolution office: how a family requests IDEA mediation (free to parents) or files a due process complaint for a hearing, with the form and contact for my state",
            "CADRE (the national center on special education dispute resolution) parent guides, and the Parent Center Hub's pages on mediation and due process",
            "free legal aid near me",
        ],
        checked=[
            ("Under IDEA, parents have the right to an independent educational evaluation at public expense if they disagree with the school's evaluation, subject to the conditions in the rule.",
             "https://www.ecfr.gov/current/title-34/section-300.502"),
            ("Section 504 requires public schools that receive federal money to provide a free appropriate public education to qualified students with disabilities.",
             "https://www.ecfr.gov/current/title-34/section-104.33"),
            ("Find your state's Parent Center.",
             "https://www.parentcenterhub.org/find-your-center/"),
            ("The Parent Center Hub explains that IDEA mediation is entirely voluntary, and has a page on the due process complaint.",
             "https://www.parentcenterhub.org/mediation/"),
            ("CADRE's parent guides explain facilitation, mediation, written state complaints, due process complaints and resolution meetings.",
             "https://cadreworks.org/resources/cadre-materials/idea-dispute-resolution-parent-guides"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="rep-payee",
        emoji="🏠",
        title="SSI or SSDI with a representative payee: know your rights",
        short="Have a say over your own money, move out, change payees, or ask for direct payment.",
        who="For adults on SSI or SSDI who have a representative payee (a parent, relative or organization that receives the benefits for them). An adult with a payee can still move out, have a say over their money, and ask to change things.",
        fields=[
            NAME, STATE,
            dict(key="benefit", label="Which benefit", type="select",
                 options=["SSI", "SSDI", "Both SSI and SSDI", "I'm not sure"]),
            dict(key="payee", label="Who is your payee now", type="text",
                 hint="Example: my mom, or an organization."),
            dict(key="goal", label="What you want", type="select",
                 options=["Move out and have more say over my money",
                          "Get a different payee",
                          "Manage my own benefits (direct payment)",
                          "Find out how my money is being spent",
                          "Report a payee who is misusing my money",
                          "Something else (I'll explain)"]),
            dict(key="details", label="Tell the story", type="textarea",
                 hint="What's happening, what you want your life to look like, and anything you're worried about."),
        ],
        body="""I need you to be my advocate. I get Social Security disability benefits and I have a representative payee. I want to understand my rights and take action.

About me:
- My name: {{name}}
- My state: {{state}}
- My benefit: {{benefit}}
- My payee: {{payee}}
- What I want: {{goal}}
- My story: {{details}}

What I want you to do:
1. Explain my rights as a beneficiary in plain language, including Social Security's own policy that every beneficiary has the right to manage their own benefits, and what has to be true for SSA to require a payee.
2. Explain what my payee is required to do: use my money for my needs and best interests, keep it separate from their own, keep records, and report to SSA. Tell me how I can ask how my money has been spent.
3. If I want to move out: explain that an adult with a payee can choose where to live, what my payee has to do about my housing and spending if I move, and how moving could change my SSI amount (for example, the rules about free food or shelter from others). Check the current rules.
4. If I want a different payee or direct payment: explain how to ask SSA, what evidence helps (for example, a statement from a doctor or someone who knows me that I can manage my money), and what happens if SSA says no, including my appeal rights.
5. If my payee may be misusing my money, tell me how to report it to SSA and what SSA can do.
6. Write the letter or statement I need (to SSA, to my payee, or both), in my voice, respectful and clear.
7. Tell me whether an ABLE account could help me save without losing benefits.""",
        free_help=[
            "my state's Protection & Advocacy organization",
            "free legal aid near me",
            "my local Social Security office",
            "a benefits counselor (for example, a Work Incentives Planning and Assistance project, if I'm working or want to)",
        ],
        checked=[
            ("Social Security's regulation says: \"Our policy is that every beneficiary has the right to manage his or her own benefits.\" (20 CFR 416.601(b)(1), for SSI.)",
             "https://www.ecfr.gov/current/title-20/section-416.601"),
            ("A payee's duties include using the benefits only for your use and benefit, keeping them separate from their own money, and accounting to SSA when asked (20 CFR 416.635).",
             "https://www.ecfr.gov/current/title-20/section-416.635"),
            ("SSA's representative payee page.",
             "https://www.ssa.gov/payee/"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="able-account",
        emoji="🐷",
        title="ABLE accounts: save money without losing disability benefits",
        short="Understand whether you qualify, how it affects SSI and Medicaid, and how to open one.",
        who="For disabled people (and the people helping them) who want to save money without going over the SSI or Medicaid asset limits.",
        fields=[
            NAME, STATE,
            dict(key="onset", label="About how old were you when your disability began?",
                 type="text"),
            dict(key="benefits", label="Benefits you get now", type="text",
                 hint="Example: SSI and Medicaid."),
            dict(key="payee", label="Do you have a representative payee or guardian?", type="select",
                 options=["No", "Yes, a representative payee", "Yes, a guardian or conservator", "Not sure"]),
            dict(key="goal", label="What you want to save for or do", type="textarea",
                 hint="Example: save for an apartment deposit, a car, school."),
        ],
        body="""I need you to be my advocate. I want to understand ABLE accounts and whether one would help me save money without losing my disability benefits.

About me:
- My name: {{name}}
- My state: {{state}}
- Age my disability began: {{onset}}
- Benefits I get now: {{benefits}}
- Payee or guardian: {{payee}}
- What I want to save for or do: {{goal}}

What I want you to do:
1. Tell me whether I'm likely eligible, using the CURRENT age-of-onset rule (it changed recently, so search for it).
2. Explain in plain language how money in an ABLE account is treated for SSI and for Medicaid, and what happens if the balance goes over the limit that matters for SSI.
3. Explain "qualified disability expenses" with examples that fit my goal, and which kinds of spending (like housing) have special rules for SSI.
4. Tell me this year's contribution limit, who can put money in, and the "ABLE to Work" extra contribution if I have a job.
5. Tell me what happens to the account when I die (the Medicaid payback rule) and whether my state limits it.
6. Help me pick a plan: does my state have its own ABLE plan, and can I join another state's plan? Compare fees and features in a simple table.
7. If I have a payee or guardian, explain who can open and control the account.
8. Give me a step-by-step checklist to open one, including reporting it to SSA if I get SSI.""",
        free_help=[
            "the ABLE National Resource Center",
            "my state's ABLE program",
            "my state's Protection & Advocacy organization",
            "a benefits counselor (Work Incentives Planning and Assistance), if I'm working",
            "free legal aid near me",
        ],
        checked=[
            ("The ABLE National Resource Center says an ABLE account is for a person whose disability began before age 46.",
             "https://www.ablenrc.org/what-is-able/what-are-able-acounts/"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="debt-validation",
        emoji="📬",
        title="Make a debt collector prove the debt (FDCPA validation)",
        short="A collector is contacting you. Ask them to prove it, in writing, without admitting anything.",
        who="For anyone contacted by a debt collector about a debt they don't recognize, think is the wrong amount, already paid, or is too old.",
        fields=[
            NAME, STATE,
            dict(key="collector", label="Debt collector's name", type="text"),
            dict(key="creditor", label="Original creditor, if you know", type="text"),
            dict(key="amount", label="Amount they say you owe", type="text"),
            dict(key="notice", label="Did they send you a validation notice? When did you get it?",
                 type="text", hint="Example: a letter dated Nov 30 that I received Dec 4."),
            dict(key="problem", label="What's wrong", type="select",
                 options=["I don't recognize this debt", "The amount is wrong",
                          "I already paid it or settled it", "I think it's too old to collect",
                          "I think it's identity theft", "I just want proof before I do anything"]),
            dict(key="contact", label="How you want them to contact you", type="select",
                 options=["In writing only", "Stop contacting me at all", "No calls at work", "No preference"]),
        ],
        body="""I need you to be my advocate. A debt collector is contacting me, and I want them to prove the debt in writing before I do anything. I don't want to admit the debt is mine or make any payment.

About the debt:
- My name: {{name}}
- My state: {{state}}
- Debt collector: {{collector}}
- Original creditor: {{creditor}}
- Amount they say I owe: {{amount}}
- Validation notice: {{notice}}
- What's wrong: {{problem}}
- How I want them to contact me: {{contact}}

What I want you to do:
1. Explain my rights under the Fair Debt Collection Practices Act and the CFPB's Regulation F in plain language, including the validation period and what happens if I dispute in writing during it.
2. Work out my deadline from the date I received the notice.
3. Write a dispute and validation request that asks for proof: the original creditor, the account details, an itemization of the amount, and proof they have the right to collect. Ask them to stop collecting until they send it. Do not admit the debt or promise to pay.
4. Include my contact preferences.
5. Check my state's statute of limitations for this kind of debt, and warn me if a payment or a written promise could restart the clock in my state.
6. If the debt is on my credit report, write a separate dispute to the credit bureaus under the Fair Credit Reporting Act.
7. If this is identity theft, tell me the identity theft steps instead.
8. Tell me how to send it with proof of delivery, and what to do if they ignore it or break the rules.""",
        free_help=[
            "the Consumer Financial Protection Bureau (CFPB) complaint portal",
            "my state's attorney general or consumer protection office",
            "free legal aid near me, especially a program that handles consumer debt or FDCPA cases",
            "the National Consumer Law Center's free resources for consumers",
            "IdentityTheft.gov, if this is identity theft",
        ],
        checked=[
            ("Under Regulation F, the \"validation period\" ends 30 days after you receive (or are assumed to receive) the validation information (12 CFR 1006.34).",
             "https://www.ecfr.gov/current/title-12/section-1006.34"),
            ("The CFPB takes complaints about debt collection and credit reports.",
             "https://www.consumerfinance.gov/complaint/"),
            ("The National Consumer Law Center has free guides, brochures and fact sheets to help consumers understand their rights.",
             "https://www.nclc.org/resources-for-consumers/"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="data-breach",
        emoji="🔐",
        title="Your data was in a breach: freeze your credit and lock things down",
        short="A step-by-step plan for the hour after you get the breach letter.",
        who="For anyone who got a data breach notice, or thinks their Social Security number, bank details, or medical information got out.",
        fields=[
            NAME, STATE,
            dict(key="company", label="Which company had the breach", type="text"),
            dict(key="data", label="What information was exposed", type="textarea",
                 hint="Copy from the notice. Example: name, SSN, date of birth, health insurance ID."),
            dict(key="notice_date", label="Date of the breach notice", type="text"),
            dict(key="done", label="What you've already done", type="textarea"),
            dict(key="signs", label="Any signs of misuse yet?", type="textarea",
                 hint="Example: a credit card I didn't open, a strange bill."),
        ],
        body="""I need you to be my advocate. My personal information was exposed in a data breach, and I want a clear, step-by-step plan to protect myself.

About the breach:
- My name: {{name}}
- My state: {{state}}
- Company: {{company}}
- What was exposed: {{data}}
- Date of the notice: {{notice_date}}
- What I've already done: {{done}}
- Signs of misuse: {{signs}}

What I want you to do:
1. Give me a step-by-step plan, in order of what to do first, based on WHAT was exposed.
2. Credit freeze: explain the difference between a credit freeze and a fraud alert, confirm that both are free by federal law, and give me the official way to place a freeze at each of the three nationwide credit bureaus.
3. If my Social Security number was exposed: tell me about the IRS Identity Protection PIN and any other freezes that matter (for example, bank account screening reports).
4. If health or insurance information was exposed: tell me how to watch for medical identity theft.
5. Passwords and accounts: which ones to change first, and how to turn on two-step login.
6. How to check my credit reports for free through the official site.
7. If there are signs of misuse: walk me through IdentityTheft.gov and the recovery steps.
8. Write a short letter to the company asking exactly what was exposed and when, what they are offering (like credit monitoring), and what they're doing about it. Check my state's data breach notification law and mention it if it helps.""",
        free_help=[
            "IdentityTheft.gov (Federal Trade Commission)",
            "AnnualCreditReport.com for free credit reports",
            "the Consumer Financial Protection Bureau (CFPB) complaint portal",
            "my state's attorney general consumer protection office",
        ],
        checked=[
            ("Federal law (15 U.S.C. 1681c-1) requires the credit bureaus to place a security freeze free of charge, and an initial fraud alert lasts at least 1 year.",
             "https://www.law.cornell.edu/uscode/text/15/1681c-1"),
            ("IdentityTheft.gov is the FTC's identity theft reporting and recovery site.",
             "https://www.identitytheft.gov/"),
            ("AnnualCreditReport.com is the official site for free credit reports.",
             "https://www.annualcreditreport.com/"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="landlord-repair",
        emoji="🔧",
        title="Get your landlord to make repairs",
        short="A written repair request that protects you, the right way for your state.",
        who="For renters with a repair problem: no heat, no hot water, leaks, mold, pests, broken locks, unsafe wiring, anything that makes the home unsafe or unlivable.",
        fields=[
            NAME, STATE,
            dict(key="city", label="City and county", type="text",
                 hint="Local housing codes matter."),
            dict(key="housing", label="Type of housing", type="select",
                 options=["Private rental", "Public housing", "Housing Choice Voucher (Section 8)",
                          "Other subsidized housing", "Mobile home lot", "I'm not sure"]),
            dict(key="problem", label="What's broken or unsafe", type="textarea"),
            dict(key="since", label="Since when", type="text"),
            dict(key="reported", label="How you've reported it so far", type="textarea",
                 hint="Example: texted the landlord on Nov 2 and Nov 15, no answer."),
            dict(key="impact", label="How it affects your health or safety", type="textarea",
                 hint="Include any disability-related needs."),
        ],
        body="""I need you to be my advocate. I rent my home, something needs repair, and I want to request it in writing in a way that protects my rights.

About my home:
- My name: {{name}}
- My state: {{state}}
- City and county: {{city}}
- Type of housing: {{housing}}
- What's broken or unsafe: {{problem}}
- Since: {{since}}
- How I've reported it so far: {{reported}}
- How it affects my health or safety: {{impact}}

What I want you to do:
1. Tell me what my state's law says about the landlord's duty to keep the home livable and make repairs, and whether my city or county has a housing code that applies.
2. Write a dated repair request letter that describes the problem, says when it started and when I reported it, cites the rules that apply, and asks for repairs by a reasonable date (use my state's notice period if there is one).
3. Explain what I can safely do if they don't fix it. Start with the safe steps: a code enforcement or housing inspection, and free legal aid.
   SELF-HELP REMEDIES NEED A VERIFIED-STATE CHECK: only name a self-help remedy (repair-and-deduct, rent escrow, or withholding rent) if you have searched and VERIFIED that it exists in my state, AND you can state its exact prerequisites (for example the written notice required, how long I must wait, any dollar cap, whether an inspection must come first), with a link to the law. If you can't verify it, don't suggest it: send me to code enforcement and legal aid instead. If you do name one, list every prerequisite in my checklist so I know what must be true BEFORE I act, and warn me plainly that withholding or deducting rent done wrong can lead to an eviction for nonpayment. Don't tell me to just stop paying rent.
4. Explain my state's protections against retaliation (like an eviction or rent increase after I complain).
5. If I'm in public housing or use a voucher, tell me how to involve the housing authority, including a voucher inspection.
6. If my disability is involved, tell me about reasonable accommodations and modifications under the Fair Housing Act and include that request if it fits.
7. Tell me how to document the problem: photos with dates, keeping copies, and sending the letter with proof of delivery.""",
        free_help=[
            "free legal aid near me",
            "my city or county's code enforcement or housing inspection office",
            "my local public housing authority, if I have a voucher or live in public housing",
            "a local tenant union or tenant rights organization",
            "if this involves my disability or discrimination: HUD's Office of Fair Housing and Equal Opportunity (FHEO) or my state or local Fair Housing Assistance Program (FHAP) agency, which take fair housing complaints",
            "my state's Protection & Advocacy organization, if this involves my disability",
        ],
        checked=[
            ("HUD's page on tenant rights, by state and program.",
             "https://www.hud.gov/topics/rental_assistance/tenantrights"),
            ("HUD's Office of Fair Housing and Equal Opportunity has a page for reporting housing discrimination.",
             "https://www.hud.gov/program_offices/fair_housing_equal_opp/online-complaint"),
        ],
    ),
    # ------------------------------------------------------------------
    dict(
        id="air-travel",
        emoji="✈️",
        title="Flying with a disability: plan ahead, or complain when it went wrong",
        short="Air Carrier Access Act rights, before the trip or after.",
        who="For travelers who need a wheelchair, boarding help, extra time, a seat that works, to bring a mobility device or service animal, or who have a hidden disability. And for when an airline got it wrong.",
        fields=[
            NAME,
            dict(key="airline", label="Airline", type="text"),
            dict(key="flight", label="Flight date and route", type="text"),
            dict(key="when", label="Before or after the trip?", type="select",
                 options=["Planning ahead", "Something went wrong and I want to complain"]),
            dict(key="needs", label="What you need", type="textarea",
                 hint="Example: wheelchair to the gate, help boarding, bringing my power wheelchair, extra time, a seat near the restroom."),
            dict(key="what_happened", label="If something went wrong: what happened", type="textarea",
                 hint="Times, places, names if you have them, and what it cost you."),
        ],
        body="""I need you to be my advocate. I'm a traveler with a disability, and I want to use my rights under the Air Carrier Access Act.

About my trip:
- My name: {{name}}
- Airline: {{airline}}
- Flight date and route: {{flight}}
- Before or after: {{when}}
- What I need: {{needs}}
- What happened, if something went wrong: {{what_happened}}

What I want you to do:
1. Explain my rights under the Air Carrier Access Act and the U.S. Department of Transportation's rule (14 CFR Part 382) for my needs, in plain language. Note which rules apply to foreign airlines.
2. If I'm planning ahead: write a short message to the airline's accessibility or special assistance desk listing exactly what I need, and tell me which requests need advance notice and how much. Give me a short script for the gate and for the airport if something goes wrong, including asking for the airline's Complaints Resolution Official (CRO).
3. If I mention a hidden disability: explain what I can ask for, and that programs like the Hidden Disabilities Sunflower lanyard are voluntary and are not the same as my legal rights.
4. If something went wrong: write a complaint to the airline that lists what happened, the rules they broke, and what I want (for example, reimbursement or repair of a damaged wheelchair). Tell me how long the airline has to answer, and how to file a complaint with the Department of Transportation.
5. If my wheelchair or mobility device was damaged, tell me what the rules say about repair or replacement and the deadline to report it.""",
        free_help=[
            "the U.S. Department of Transportation's Office of Aviation Consumer Protection",
            "the airline's Complaints Resolution Official (CRO), at the airport",
            "my state's Protection & Advocacy organization",
        ],
        checked=[
            ("The Air Carrier Access Act is 49 U.S.C. 41705, and DOT's rule is 14 CFR Part 382, which applies to all flights of U.S. airlines and to flights to or from the U.S. by foreign airlines.",
             "https://www.transportation.gov/airconsumer/passengers-disabilities"),
            ("U.S. airlines must make a Complaints Resolution Official (CRO) available at each airport they serve, whenever they are operating there (14 CFR 382.151).",
             "https://www.ecfr.gov/current/title-14/section-382.151"),
        ],
    ),
]

# 🧭 Free help that exists everywhere, linked from the "how to use" page.
# Each link was opened on CHECKED_ON. (Some .gov sites refuse automated
# requests; those were confirmed via a same-week Internet Archive snapshot
# and noted in the README.)
FREE_HELP_DIRECTORY = [
    ("Find free legal aid (Legal Services Corporation)", "https://www.lsc.gov/about-lsc/what-legal-aid/i-need-legal-help"),
    ("Find your state's Protection & Advocacy organization (NDRN)", "https://www.ndrn.org/about/ndrn-member-agencies/"),
    ("Find your state insurance department (NAIC)", "https://content.naic.org/state-insurance-departments"),
    ("Health insurance appeals (HealthCare.gov)", "https://www.healthcare.gov/appeal-insurance-company-decision/"),
    ("Medicare appeals (Medicare.gov)", "https://www.medicare.gov/providers-services/claims-appeals-complaints/appeals"),
    ("Medical bill rights and the No Surprises Help Desk (CMS)", "https://www.cms.gov/medical-bill-rights"),
    ("Submit a complaint (Consumer Financial Protection Bureau)", "https://www.consumerfinance.gov/complaint/"),
    ("Identity theft reporting and recovery (FTC)", "https://www.identitytheft.gov/"),
    ("Job Accommodation Network (JAN)", "https://askjan.org/"),
    ("Find your Parent Center (special education)", "https://www.parentcenterhub.org/find-your-center/"),
    ("ABLE National Resource Center", "https://www.ablenrc.org/"),
    ("Air travel and disability (U.S. DOT)", "https://www.transportation.gov/airconsumer/passengers-disabilities"),
    ("Report housing discrimination, including disability (HUD Fair Housing)", "https://www.hud.gov/program_offices/fair_housing_equal_opp/online-complaint"),
    ("Free resources for consumers, including debt (National Consumer Law Center)", "https://www.nclc.org/resources-for-consumers/"),
    ("Special education dispute resolution guides for parents (CADRE)", "https://cadreworks.org/resources/cadre-materials/idea-dispute-resolution-parent-guides"),
    ("Find your state education agency's dispute resolution contacts (CADRE)", "https://cadreworks.org/find-state-agency-parent-center-information"),
]
