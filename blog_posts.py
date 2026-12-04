"""Articles for the GigGuard blog. Each body item is ("h", heading), ("p", paragraph) or ("ul", [items])."""

POSTS = [
    {
        "slug": "7-warning-signs-of-a-fake-freelance-job-offer",
        "title": "7 warning signs of a fake freelance job offer",
        "tag": "Scam awareness", "minutes": 4,
        "summary": "Most fake offers share the same few habits. Learn to spot them before you reply.",
        "body": [
            ("p", "Fake offers look different on the surface, but they usually rely on the same tricks. One warning sign is a reason to slow down. Several together are a reason to walk away."),
            ("ul", [
                "They ask you to pay first. Registration fees, training kits, software licences and security deposits are all fees to get work. Real clients pay you, not the other way round.",
                "Strange payment methods. Gift cards, crypto, or a cheque you must cash and send part of back.",
                "The chat moves off the platform fast. Telegram or WhatsApp means no platform protection and no record.",
                "The pay is too good for the work. Very high pay for easy tasks with no experience is bait.",
                "Pressure to hurry. Words like urgent, today only or limited slots stop you from checking.",
                "Vague details. No company name, no scope, no deadline, no payment terms.",
                "A free test project that is really the job. If the sample is the finished work, you are working for free.",
            ]),
            ("h", "What to do"),
            ("p", "Stop and read the offer again. Ask for the missing details in writing, search the company name, and never send money. A GigGuard check lists these warning signs for you with a reason for each one."),
        ],
    },
    {
        "slug": "never-pay-to-get-a-job",
        "title": "Why you should never pay to get a job",
        "tag": "Scam awareness", "minutes": 3,
        "summary": "Registration fees, training kits and verification charges are the most common freelance scam.",
        "body": [
            ("p", "A real client pays a freelancer for work. If someone asks you to pay before you start, treat it as a serious warning sign, even if the amount is small."),
            ("h", "How the fee is disguised"),
            ("ul", ["A registration or account activation fee", "A training kit, software or equipment you must buy", "A refundable security deposit", "A verification or processing charge"]),
            ("h", "Why small amounts are used"),
            ("p", "Scammers ask for small amounts because many people think it is worth the risk. Across many victims it adds up, and the job never appears."),
            ("h", "If you already paid"),
            ("ul", ["Stop all contact and do not pay again.", "Keep every message, receipt and screenshot as proof.", "Contact your bank or payment provider quickly. Speed matters.", "Report the offer to the platform and to your local cybercrime authority."]),
        ],
    },
    {
        "slug": "what-a-freelance-contract-must-include",
        "title": "What a freelance contract must include",
        "tag": "Contracts", "minutes": 5,
        "summary": "Seven terms that protect both sides. If one is missing, ask for it before you start.",
        "body": [
            ("p", "A contract does not need to be long. It needs to answer the questions that cause arguments later. Here are the seven terms GigGuard looks for."),
            ("ul", [
                "Payment: the amount, the schedule and what happens if a payment is late.",
                "Deadline: the delivery dates, or a clear timeline.",
                "Scope of work: what exactly you will deliver, and what is not included.",
                "Revisions: how many rounds of changes are included.",
                "Ownership: who owns the work, and when the rights move to the client (ideally after final payment).",
                "Termination: how either side can end the agreement and what is paid if it ends early.",
                "Dispute handling: how disagreements will be solved.",
            ]),
            ("h", "Keep it in writing"),
            ("p", "Even a simple email or message that both sides confirm is better than a verbal promise. Save it in your evidence vault so you can find it later."),
        ],
    },
    {
        "slug": "how-to-handle-scope-creep-politely",
        "title": "How to handle scope creep politely",
        "tag": "Working with clients", "minutes": 4,
        "summary": "Clients rarely mean to take advantage. Here is a calm way to say that extra work costs extra.",
        "body": [
            ("p", "Scope creep happens when small extra requests slowly turn into a much bigger job, with no extra pay. It is usually not bad intent. The fix is to make the extra work visible."),
            ("h", "Four steps"),
            ("ul", [
                "Compare the new request with the original brief. If it was not agreed, it is extra.",
                "Say so kindly: This is a great idea. It is outside the original scope, so I can send a quick quote for it.",
                "Offer options: add it to the price, swap it for something in the plan, or do it in a later phase.",
                "Confirm the decision in writing before you start.",
            ]),
            ("p", "The GigGuard scope creep tool compares your original requirements with a new request and shows how much of it is new."),
        ],
    },
    {
        "slug": "get-paid-safely-with-milestones",
        "title": "How to get paid safely with milestones",
        "tag": "Payments", "minutes": 4,
        "summary": "Split big projects into paid stages so you are never far ahead of your money.",
        "body": [
            ("p", "The safest way to work with a new client is to never be more than one small step ahead of the payment. Milestones make that easy."),
            ("ul", [
                "Agree the milestones and the amount for each one before you start.",
                "Ask for an advance on larger projects, so both sides have something at stake.",
                "Deliver in stages and invoice each stage when it is done.",
                "Share previews or low-quality drafts until the final payment arrives.",
                "Do not hand over final files before you are paid in full.",
            ]),
            ("h", "Track what is unpaid"),
            ("p", "Use the payment exposure calculator to see how much finished work has not been paid yet. If the number grows, pause until the next payment arrives."),
        ],
    },
    {
        "slug": "how-to-check-if-a-client-is-real",
        "title": "How to check if a client is real",
        "tag": "Verification", "minutes": 4,
        "summary": "A few quick checks can tell you a lot about who is on the other side of the screen.",
        "body": [
            ("p", "You do not need special tools to do a basic check. Spend ten minutes before you start work."),
            ("ul", [
                "Does the email match the company? A company name with a free email address is worth a second look.",
                "Does the company have a website, and does it look real and consistent?",
                "Can you find the company and the person on LinkedIn or another business site?",
                "Search the company name together with the word scam or reviews.",
                "Ask for a short video call. Real clients usually agree.",
                "On a platform, look at the client's history, reviews and payment record.",
            ]),
            ("h", "Use more than one signal"),
            ("p", "One odd detail may be innocent. Several together are a pattern. The GigGuard client check looks at the email, company, website and profile age and tells you what does not match."),
        ],
    },
]


def get_post(slug):
    return next((p for p in POSTS if p["slug"] == slug), None)
