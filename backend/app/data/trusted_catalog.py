"""Official Pakistani sources TrustPK treats as the starting knowledge base.

Each record is a publisher, not a scraped page. The scheduler later refreshes the
live page text for these same domains.
"""

TRUSTED_CATALOG: list[dict[str, str]] = [
    {
        "key": "catalog:pakistan-gov",
        "name": "Government of Pakistan",
        "category": "government",
        "url": "https://pakistan.gov.pk",
        "summary": (
            "pakistan.gov.pk is the official web portal of the Government of Pakistan. "
            "Federal announcements, ministry links, and citizen services that appear only on "
            "private blogs, WhatsApp, or fee-payment pages are not official."
        ),
    },
    {
        "key": "catalog:pid",
        "name": "Press Information Department",
        "category": "government",
        "url": "https://pid.gov.pk",
        "summary": (
            "The Press Information Department (PID) publishes official press releases of the "
            "Government of Pakistan. A government news claim that PID and the relevant ministry "
            "have not announced should not be treated as confirmed."
        ),
    },
    {
        "key": "catalog:moib",
        "name": "Ministry of Information and Broadcasting",
        "category": "government",
        "url": "https://moib.gov.pk",
        "summary": (
            "The Ministry of Information and Broadcasting is an official publisher of federal "
            "public information. Official notices are posted on moib.gov.pk and PID, not through "
            "personal social-media accounts asking for money."
        ),
    },
    {
        "key": "catalog:finance",
        "name": "Finance Division",
        "category": "government",
        "url": "https://www.finance.gov.pk",
        "summary": (
            "The Finance Division publishes the federal budget, economic notifications, and "
            "official relief or payment decisions. Relief schemes are not confirmed by a "
            "JazzCash or EasyPaisa message."
        ),
    },
    {
        "key": "catalog:fbr",
        "name": "Federal Board of Revenue",
        "category": "government",
        "url": "https://www.fbr.gov.pk",
        "summary": (
            "FBR is the official tax authority. FBR does not ask people to send OTPs, card "
            "numbers, or tax payments to a personal account. The official site is fbr.gov.pk."
        ),
    },
    {
        "key": "catalog:nadra",
        "name": "NADRA",
        "category": "government",
        "url": "https://www.nadra.gov.pk",
        "summary": (
            "NADRA is the official identity authority for CNIC and NICOP services. NADRA does not "
            "collect CNIC photos or fees over WhatsApp. The official website is nadra.gov.pk."
        ),
    },
    {
        "key": "catalog:hec",
        "name": "Higher Education Commission",
        "category": "hec",
        "url": "https://www.hec.gov.pk",
        "summary": (
            "The Higher Education Commission (HEC) recognizes universities and publishes official "
            "scholarship and attestation notices at hec.gov.pk. A university or scholarship site "
            "that is not linked from HEC should not be assumed to be official."
        ),
    },
    {
        "key": "catalog:hec-scholarships",
        "name": "HEC Scholarships",
        "category": "scholarship",
        "url": "https://scholarships.hec.gov.pk",
        "summary": (
            "HEC's scholarship portal lists official HEC-funded awards, including need-based and "
            "overseas programmes. Applications and results are published on scholarships.hec.gov.pk "
            "or hec.gov.pk. HEC scholarships do not require a registration fee sent on JazzCash."
        ),
    },
    {
        "key": "catalog:ehsaas-ug",
        "name": "Ehsaas Undergraduate Scholarship",
        "category": "scholarship",
        "url": "https://ehsaas.hec.gov.pk",
        "summary": (
            "The Ehsaas Undergraduate Scholarship is an official HEC need-based scholarship for "
            "students at public universities in Pakistan. The official portal is ehsaas.hec.gov.pk. "
            "Anyone asking for a fee, CNIC photo, or WhatsApp registration is not the official process."
        ),
    },
    {
        "key": "catalog:bisp",
        "name": "Benazir Income Support Programme",
        "category": "scheme",
        "url": "https://www.bisp.gov.pk",
        "summary": (
            "BISP is the official social-protection programme, previously associated with Ehsaas "
            "cash payments. Payment news is published on bisp.gov.pk. BISP does not ask beneficiaries "
            "to pay a fee to release their installment."
        ),
    },
    {
        "key": "catalog:pbm",
        "name": "Pakistan Bait-ul-Mal",
        "category": "scheme",
        "url": "https://www.pbm.gov.pk",
        "summary": (
            "Pakistan Bait-ul-Mal is the official welfare organization for individual financial "
            "assistance. Applications go through pbm.gov.pk, not through agents charging a fee."
        ),
    },
    {
        "key": "catalog:pmyp",
        "name": "Prime Minister Youth Programme",
        "category": "scheme",
        "url": "https://www.pmyp.gov.pk",
        "summary": (
            "The Prime Minister's Youth Programme publishes official youth schemes, including loan, "
            "skills, and laptop programmes, at pmyp.gov.pk. A laptop or loan message that demands "
            "an advance payment is not an official PMYP notice."
        ),
    },
    {
        "key": "catalog:pass",
        "name": "Prime Minister's Youth Business and Agriculture Loan (PASS)",
        "category": "scheme",
        "url": "https://www.pass.gov.pk",
        "summary": (
            "PASS publishes the official youth business and agriculture loan scheme. Applications "
            "are submitted through pass.gov.pk and partner banks. Consultants who ask for an "
            "up-front cash fee are not the official channel."
        ),
    },
    {
        "key": "catalog:navttc",
        "name": "NAVTTC",
        "category": "scheme",
        "url": "https://navttc.gov.pk",
        "summary": (
            "The National Vocational and Technical Training Commission publishes official skills "
            "training programmes at navttc.gov.pk."
        ),
    },
    {
        "key": "catalog:njp",
        "name": "National Job Portal",
        "category": "jobs",
        "url": "https://njp.gov.pk",
        "summary": (
            "The National Job Portal lists official federal vacancies at njp.gov.pk. A job offer "
            "that asks for a fee or a WhatsApp deposit is not an official recruitment notice."
        ),
    },
    {
        "key": "catalog:fpsc",
        "name": "Federal Public Service Commission",
        "category": "jobs",
        "url": "https://www.fpsc.gov.pk",
        "summary": (
            "FPSC is the official federal recruitment commission. Advertisements and results are "
            "published on fpsc.gov.pk. FPSC does not sell forms through agents."
        ),
    },
    {
        "key": "catalog:ppsc",
        "name": "Punjab Public Service Commission",
        "category": "jobs",
        "url": "https://www.ppsc.gop.pk",
        "summary": (
            "PPSC publishes official Punjab government recruitment on ppsc.gop.pk."
        ),
    },
    {
        "key": "catalog:moitt",
        "name": "Ministry of IT and Telecommunication",
        "category": "government",
        "url": "https://moitt.gov.pk",
        "summary": (
            "The Ministry of IT and Telecommunication publishes official digital-skills and "
            "technology programmes at moitt.gov.pk."
        ),
    },
    {
        "key": "catalog:pta",
        "name": "Pakistan Telecommunication Authority",
        "category": "government",
        "url": "https://www.pta.gov.pk",
        "summary": (
            "PTA is the official telecom regulator. SIM, device, and blocking notices are published "
            "on pta.gov.pk. PTA does not ask for a fee over a private message."
        ),
    },
    {
        "key": "catalog:sbp",
        "name": "State Bank of Pakistan",
        "category": "government",
        "url": "https://www.sbp.org.pk",
        "summary": (
            "The State Bank of Pakistan publishes official banking, loan, and payment regulations "
            "at sbp.org.pk. A bank scheme advertised only on a non-bank domain is not confirmed."
        ),
    },
    {
        "key": "catalog:secp",
        "name": "Securities and Exchange Commission of Pakistan",
        "category": "government",
        "url": "https://www.secp.gov.pk",
        "summary": (
            "SECP is the official corporate regulator. Company and investment warnings are published "
            "on secp.gov.pk."
        ),
    },
    {
        "key": "catalog:ecp",
        "name": "Election Commission of Pakistan",
        "category": "government",
        "url": "https://www.ecp.gov.pk",
        "summary": (
            "The Election Commission of Pakistan publishes official election notices at ecp.gov.pk."
        ),
    },
    {
        "key": "catalog:ndma",
        "name": "National Disaster Management Authority",
        "category": "government",
        "url": "https://www.ndma.gov.pk",
        "summary": (
            "NDMA publishes official disaster alerts and relief announcements at ndma.gov.pk. "
            "Relief payments are not confirmed by a private account number."
        ),
    },
    {
        "key": "catalog:punjab",
        "name": "Government of Punjab",
        "category": "government",
        "url": "https://punjab.gov.pk",
        "summary": "punjab.gov.pk is the official portal of the Government of Punjab.",
    },
    {
        "key": "catalog:sindh",
        "name": "Government of Sindh",
        "category": "government",
        "url": "https://www.sindh.gov.pk",
        "summary": "sindh.gov.pk is the official portal of the Government of Sindh.",
    },
    {
        "key": "catalog:kp",
        "name": "Government of Khyber Pakhtunkhwa",
        "category": "government",
        "url": "https://kp.gov.pk",
        "summary": "kp.gov.pk is the official portal of the Government of Khyber Pakhtunkhwa.",
    },
    {
        "key": "catalog:balochistan",
        "name": "Government of Balochistan",
        "category": "government",
        "url": "https://balochistan.gov.pk",
        "summary": "balochistan.gov.pk is the official portal of the Government of Balochistan.",
    },
]
