"""Official domains and free webmail providers for deterministic spoofing checks."""

from typing import Dict, Set

# Curated official domains of major Indian & global recruiters targeted in campus/fresher scams
OFFICIAL_COMPANY_DOMAINS: Dict[str, Set[str]] = {
    "TCS": {"tcs.com", "tcsion.com", "nextstep.tcs.com"},
    "Infosys": {"infosys.com", "infytq.infosys.com"},
    "Wipro": {"wipro.com"},
    "HCLTech": {"hcltech.com", "hcl.com"},
    "Tech Mahindra": {"techmahindra.com"},
    "Cognizant": {"cognizant.com"},
    "Accenture": {"accenture.com"},
    "Capgemini": {"capgemini.com"},
    "LTIMindtree": {"ltimindtree.com", "lntinfotech.com"},
    "Deloitte": {"deloitte.com"},
    "IBM": {"ibm.com"},
    "Google": {"google.com", "careers.google.com"},
    "Microsoft": {"microsoft.com", "careers.microsoft.com"},
    "Amazon": {"amazon.com", "amazon.jobs", "amazon.in"},
    "Flipkart": {"flipkart.com", "flipkartcareers.com"},
    "Razorpay": {"razorpay.com"},
    "Paytm": {"paytm.com"},
    "Zomato": {"zomato.com"},
    "Swiggy": {"swiggy.com"},
    "PhonePe": {"phonepe.com"},
    "CRED": {"cred.club"},
    "Meesho": {"meesho.com"},
    "Zoho": {"zoho.com", "zohocorp.com"},
    "Freshworks": {"freshworks.com"},
    "Oracle": {"oracle.com"},
    "SAP": {"sap.com"},
    "Cisco": {"cisco.com"},
    "Intel": {"intel.com"},
    "NVIDIA": {"nvidia.com"},
    "Adobe": {"adobe.com"},
    "Salesforce": {"salesforce.com"},
    "Goldman Sachs": {"gs.com", "goldmansachs.com"},
    "JPMorgan Chase": {"jpmorganchase.com", "jpmorgan.com"},
    "Morgan Stanley": {"morganstanley.com"},
    "Reliance / Jio": {"ril.com", "jio.com"},
    "Tata Motors": {"tatamotors.com"},
    "AICTE": {"aicte-india.org", "internship.aicte-india.org"},
    "Internshala": {"internshala.com"},
    "Naukri": {"naukri.com"},
    "LinkedIn": {"linkedin.com"},
}

ALL_OFFICIAL_DOMAINS: Set[str] = {
    domain for domains in OFFICIAL_COMPANY_DOMAINS.values() for domain in domains
}

FREE_WEBMAIL_DOMAINS: Set[str] = {
    "gmail.com",
    "googlemail.com",
    "yahoo.com",
    "yahoo.in",
    "yahoo.co.in",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "rediffmail.com",
    "proton.me",
    "protonmail.com",
    "icloud.com",
    "aol.com",
    "zohomail.in",
    "gmx.com",
    "yandex.com",
    "mail.com",
}

URL_SHORTENER_DOMAINS: Set[str] = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "rb.gy",
    "cutt.ly",
    "is.gd",
    "shorturl.at",
    "tiny.cc",
    "ow.ly",
    "buff.ly",
    "rebrand.ly",
    "goo.gl",
    "lnkd.in",
}
