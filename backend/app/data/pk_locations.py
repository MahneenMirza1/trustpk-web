"""Reference location data for region -> district -> city filtering.

Districts follow the administrative lists published by provincial governments at the time of
writing; cities are district headquarters. Admins should extend this as boundaries change.
"""

REGIONS = [
    "Federal",
    "Punjab",
    "Sindh",
    "Khyber Pakhtunkhwa",
    "Balochistan",
    "Islamabad Capital Territory",
    "Azad Jammu & Kashmir",
    "Gilgit-Baltistan",
]

_DISTRICTS: dict[str, list[str]] = {
    "Punjab": [
        "Attock", "Bahawalnagar", "Bahawalpur", "Bhakkar", "Chakwal", "Chiniot", "Dera Ghazi Khan",
        "Faisalabad", "Gujranwala", "Gujrat", "Hafizabad", "Jhang", "Jhelum", "Kasur", "Khanewal",
        "Khushab", "Kot Addu", "Lahore", "Layyah", "Lodhran", "Mandi Bahauddin", "Mianwali", "Multan",
        "Murree", "Muzaffargarh", "Nankana Sahib", "Narowal", "Okara", "Pakpattan", "Rahim Yar Khan",
        "Rajanpur", "Rawalpindi", "Sahiwal", "Sargodha", "Sheikhupura", "Sialkot", "Talagang", "Taunsa",
        "Toba Tek Singh", "Vehari", "Wazirabad",
    ],
    "Sindh": [
        "Badin", "Dadu", "Ghotki", "Hyderabad", "Jacobabad", "Jamshoro", "Karachi Central", "Karachi East",
        "Karachi South", "Karachi West", "Kemari", "Korangi", "Malir", "Kashmore", "Khairpur", "Larkana",
        "Matiari", "Mirpur Khas", "Naushahro Feroze", "Shaheed Benazirabad", "Qambar Shahdadkot", "Sanghar",
        "Shikarpur", "Sujawal", "Sukkur", "Tando Allahyar", "Tando Muhammad Khan", "Tharparkar", "Thatta",
        "Umerkot",
    ],
    "Khyber Pakhtunkhwa": [
        "Abbottabad", "Bajaur", "Bannu", "Battagram", "Buner", "Charsadda", "Chitral Lower", "Chitral Upper",
        "Dera Ismail Khan", "Hangu", "Haripur", "Karak", "Khyber", "Kohat", "Kohistan Lower", "Kohistan Upper",
        "Kolai-Palas", "Kurram", "Lakki Marwat", "Lower Dir", "Malakand", "Mansehra", "Mardan", "Mohmand",
        "North Waziristan", "Nowshera", "Orakzai", "Peshawar", "Shangla", "South Waziristan", "Swabi", "Swat",
        "Tank", "Torghar", "Upper Dir",
    ],
    "Balochistan": [
        "Awaran", "Barkhan", "Chagai", "Chaman", "Dera Bugti", "Duki", "Gwadar", "Harnai", "Hub", "Jafarabad",
        "Jhal Magsi", "Kachhi", "Kalat", "Kech", "Kharan", "Khuzdar", "Killa Abdullah", "Killa Saifullah",
        "Kohlu", "Lasbela", "Loralai", "Mastung", "Musakhel", "Nasirabad", "Nushki", "Panjgur", "Pishin",
        "Quetta", "Sherani", "Sibi", "Sohbatpur", "Surab", "Usta Muhammad", "Washuk", "Zhob", "Ziarat",
    ],
    "Islamabad Capital Territory": ["Islamabad"],
    "Azad Jammu & Kashmir": [
        "Bagh", "Bhimber", "Hattian Bala", "Haveli", "Kotli", "Mirpur", "Muzaffarabad", "Neelum", "Poonch",
        "Sudhnoti",
    ],
    "Gilgit-Baltistan": [
        "Astore", "Darel", "Diamer", "Ghanche", "Ghizer", "Gilgit", "Gupis-Yasin", "Hunza", "Kharmang", "Nagar",
        "Roundu", "Shigar", "Skardu", "Tangir",
    ],
}

# District headquarters where the city name differs from the district name.
_HQ_OVERRIDES = {
    "Karachi Central": "Karachi", "Karachi East": "Karachi", "Karachi South": "Karachi", "Karachi West": "Karachi",
    "Kemari": "Karachi", "Korangi": "Karachi", "Malir": "Karachi",
    "Shaheed Benazirabad": "Nawabshah", "Qambar Shahdadkot": "Qambar", "Tharparkar": "Mithi",
    "Kech": "Turbat", "Lasbela": "Uthal", "Chagai": "Dalbandin", "Kachhi": "Dhadar", "Jafarabad": "Dera Allah Yar",
    "Nasirabad": "Dera Murad Jamali",
    "Lower Dir": "Timergara", "Upper Dir": "Dir", "Swat": "Mingora", "Malakand": "Batkhela", "Kurram": "Parachinar",
    "Bajaur": "Khar", "North Waziristan": "Miranshah", "South Waziristan": "Wana", "Shangla": "Alpuri",
    "Buner": "Daggar", "Chitral Lower": "Chitral", "Chitral Upper": "Booni", "Kohistan Upper": "Dassu",
    "Kohistan Lower": "Pattan", "Kolai-Palas": "Palas", "Dera Ismail Khan": "Dera Ismail Khan",
    "Poonch": "Rawalakot", "Sudhnoti": "Pallandri", "Neelum": "Athmuqam", "Haveli": "Forward Kahuta",
    "Ghanche": "Khaplu", "Diamer": "Chilas", "Ghizer": "Gahkuch", "Hunza": "Aliabad",
}


def get_locations() -> dict:
    """{region: {district: [cities]}} for every non-federal region."""
    return {
        region: {d: [_HQ_OVERRIDES.get(d, d)] for d in districts}
        for region, districts in _DISTRICTS.items()
    }


def district_for_city(region: str, city: str) -> str | None:
    target = city.strip().lower()
    for district, cities in get_locations().get(region, {}).items():
        if any(c.lower() == target for c in cities):
            return district
    return None
