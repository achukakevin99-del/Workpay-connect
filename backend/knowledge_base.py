"""Curated answers. This is keyword matching, NOT a generative AI model, so it cannot invent text."""
import re

# Each topic: keywords (English + Kiswahili), question, answer, checklist, source key (or None)
TOPICS = [
 {"id": "contract", "source": "employment_act",
  "keywords": "contract contracts written employment included particulars mkataba mikataba maandishi ajira",
  "en": ("What should be included in an employment contract?",
         "Under section 9 of the Employment Act, work lasting three months or more needs a written contract. Section 10 lists the particulars it should state.",
         ["Names; employee's age, sex and permanent address", "Job description, start date, place and hours of work",
          "Pay, how it is calculated and when it is paid", "Leave, sick pay, pension and notice period"]),
  "sw": ("Mkataba wa ajira unapaswa kuwa na nini?",
         "Chini ya kifungu cha 9 cha Sheria ya Ajira, kazi ya miezi mitatu au zaidi inahitaji mkataba wa maandishi. Kifungu cha 10 kinaorodhesha maelezo yanayopaswa kuwemo.",
         ["Majina; umri, jinsia na anwani ya kudumu ya mfanyakazi", "Maelezo ya kazi, tarehe ya kuanza, mahali na saa za kazi",
          "Mshahara, unavyokokotolewa na unavyolipwa lini", "Likizo, malipo ya ugonjwa, pensheni na muda wa notisi"])},
 {"id": "rights", "source": "employment_act",
  "keywords": "worker workers rights leave annual maternity paternity rest haki mfanyakazi wafanyakazi likizo uzazi mapumziko",
  "en": ("What are basic worker rights?",
         "Examples in the Employment Act (sections 27 to 29). Conditions apply, so read the sections.",
         ["At least one rest day in every seven days", "At least 21 working days of paid annual leave after 12 consecutive months",
          "Three months of maternity leave with full pay", "Two weeks of paternity leave with full pay"]),
  "sw": ("Haki za msingi za mfanyakazi ni zipi?",
         "Mifano kutoka Sheria ya Ajira (vifungu vya 27 hadi 29). Kuna masharti, kwa hivyo soma vifungu.",
         ["Angalau siku moja ya mapumziko katika kila siku saba", "Angalau siku 21 za kazi za likizo yenye malipo baada ya miezi 12 mfululizo",
          "Likizo ya uzazi ya miezi mitatu kwa mama, yenye malipo kamili", "Likizo ya wiki mbili kwa baba, yenye malipo kamili"])},
 {"id": "employer", "source": "employment_act",
  "keywords": "employer employers responsibilities duties obligations mwajiri waajiri majukumu wajibu",
  "en": ("What are an employer's responsibilities?",
         "Key duties under the Employment Act include the following. This is not the full list.",
         ["Provide a written contract where required (section 9)", "Pay wages in full and on time (sections 17 and 18)",
          "Give itemised pay statements where section 20 applies", "Allow rest days and leave (sections 27 to 29)"]),
  "sw": ("Mwajiri ana majukumu gani?",
         "Majukumu muhimu chini ya Sheria ya Ajira ni pamoja na haya. Hii si orodha kamili.",
         ["Kutoa mkataba wa maandishi pale unapohitajika (kifungu cha 9)", "Kulipa mshahara kamili na kwa wakati (vifungu vya 17 na 18)",
          "Kutoa taarifa ya malipo pale kifungu cha 20 kinapotumika", "Kuruhusu mapumziko na likizo (vifungu vya 27 hadi 29)"])},
 {"id": "salary", "source": "employment_act",
  "keywords": "salary wage wages payslip pay statement deductions documentation mshahara ujira malipo makato",
  "en": ("What salary and payment documents matter?",
         "Section 20 requires an itemised pay statement, with some exceptions (for example casual employees and employment of six months or less). Section 19 limits deductions.",
         ["Pay statement showing gross pay and deductions", "Bank or mobile money records", "A copy of your contract"]),
  "sw": ("Ni nyaraka gani za mshahara na malipo ni muhimu?",
         "Kifungu cha 20 kinataka taarifa ya malipo yenye mchanganuo, isipokuwa baadhi ya kesi (kwa mfano vibarua na ajira ya miezi sita au chini). Kifungu cha 19 kinaweka mipaka ya makato.",
         ["Taarifa ya malipo inayoonyesha mshahara ghafi na makato", "Kumbukumbu za benki au pesa kwa simu", "Nakala ya mkataba wako"])},
 {"id": "conditions", "source": "employment_act",
  "keywords": "working conditions hours overtime safety rest mazingira saa usalama ziada",
  "en": ("What about working conditions?",
         "Section 27 requires employers to regulate working hours and give at least one rest day every seven days. I do not have verified figures for maximum hours or overtime rates; these can depend on the sector. Ask a labour officer.",
         ["Check hours in your contract", "Keep your own record of hours worked", "Report safety concerns in writing"]),
  "sw": ("Vipi kuhusu mazingira ya kazi?",
         "Kifungu cha 27 kinamtaka mwajiri kupanga saa za kazi na kutoa angalau siku moja ya mapumziko kila siku saba. Sina takwimu zilizothibitishwa za saa za juu au malipo ya ziada; zinaweza kutegemea sekta. Muulize afisa wa kazi.",
         ["Angalia saa za kazi kwenye mkataba", "Weka kumbukumbu yako ya saa ulizofanya kazi", "Ripoti masuala ya usalama kwa maandishi"])},
 {"id": "permit", "source": "class_d",
  "keywords": "foreign foreigner national permit permits visa immigration expatriate kibali vibali mgeni wageni uhamiaji",
  "en": ("What are the requirements for employing a foreign national in Kenya?",
         "A foreign national needs the appropriate permit or pass. For Class D (employment), the Immigration eFNS list includes the items below, among others. Check the official page for the full, current list and fees. I cannot decide whether anyone is eligible.",
         ["Application forms and employer cover letter", "Passport, photos, certificates and CV",
          "Kenyan understudy details and documents", "Company registration and KRA Tax Compliance Certificate"]),
  "sw": ("Ni masharti gani ya kumwajiri raia wa kigeni nchini Kenya?",
         "Raia wa kigeni anahitaji kibali au pasi inayofaa. Kwa Daraja D (ajira), orodha ya eFNS ya Uhamiaji inajumuisha yafuatayo, miongoni mwa mengine. Angalia ukurasa rasmi kwa orodha kamili na ada za sasa. Siwezi kuamua kama mtu anastahili.",
         ["Fomu za maombi na barua ya mwajiri", "Pasipoti, picha, vyeti na wasifu (CV)",
          "Maelezo na nyaraka za Mkenya anayejifunza kazi hiyo", "Usajili wa kampuni na cheti cha KRA cha kutimiza kodi"])},
 {"id": "dispute", "source": "employment_act",
  "keywords": "dispute disputes unfair dismissal dismissed fire fired sack sacked terminate terminated complaint notice mgogoro migogoro kufukuzwa nimefukuzwa malalamiko notisi",
  "en": ("What can I do about an employment dispute?",
         "Section 47 allows an employee who was summarily or unfairly dismissed to complain to a labour officer within three months of dismissal. Section 35 deals with notice. Get advice quickly.",
         ["Write down dates and events", "Keep your contract, pay records and letters", "Contact a labour officer or an advocate"]),
  "sw": ("Nifanye nini kuhusu mgogoro wa kazi?",
         "Kifungu cha 47 kinamruhusu mfanyakazi aliyefukuzwa ghafla au isivyo haki kulalamika kwa afisa wa kazi ndani ya miezi mitatu tangu kufukuzwa. Kifungu cha 35 kinahusu notisi. Tafuta ushauri mapema.",
         ["Andika tarehe na matukio", "Hifadhi mkataba, kumbukumbu za malipo na barua", "Wasiliana na afisa wa kazi au wakili"])},
 {"id": "documents", "source": None,
  "keywords": "documents request starting start job before basic documentation nyaraka kuanza kabla hati",
  "en": ("What documents should I request before starting a job?",
         "A practical checklist (good practice, not a statement of legal requirements):",
         ["Written offer or contract", "Job description", "Pay, deductions and pay dates in writing", "Workplace rules and disciplinary procedure"]),
  "sw": ("Niombe nyaraka gani kabla ya kuanza kazi?",
         "Orodha ya vitendo (mazoea mazuri, si tamko la masharti ya kisheria):",
         ["Barua ya ajira au mkataba wa maandishi", "Maelezo ya kazi", "Mshahara, makato na tarehe za malipo kwa maandishi", "Kanuni za kazi na utaratibu wa nidhamu"])},
 {"id": "invoice", "source": "etims",
  "keywords": "prepare invoice invoices etims tax ankara kutayarisha kodi",
  "en": ("How do I prepare an invoice?",
         "Use the Payment Readiness Hub. Its documents are not eTIMS tax invoices; check KRA eTIMS where a tax invoice is needed.",
         ["Your business name and the client's details", "Unique number, date and deadline", "Description, quantity, unit price and total", "How the client should pay"]),
  "sw": ("Nitatayarishaje ankara?",
         "Tumia Kituo cha Maandalizi ya Malipo. Ankara zake si ankara za kodi za eTIMS; angalia KRA eTIMS pale ankara ya kodi inapohitajika.",
         ["Jina la biashara yako na maelezo ya mteja", "Nambari ya kipekee, tarehe na mwisho wa kulipa", "Maelezo, idadi, bei ya kimoja na jumla", "Namna mteja atakavyolipa"])},
 {"id": "unpaid", "source": None,
  "keywords": "follow unpaid overdue late client not paid debt fuatilia haijalipwa deni mteja chelewa",
  "en": ("How can I follow up on an unpaid invoice?",
         "A practical approach (not legal advice):",
         ["Confirm the client received the invoice", "Send a polite written reminder with the number and amount",
          "Follow with a firmer written notice and a clear date", "Keep records and seek legal advice if still unpaid"]),
  "sw": ("Nitafuatiliaje ankara ambayo haijalipwa?",
         "Njia ya vitendo (si ushauri wa kisheria):",
         ["Thibitisha mteja alipokea ankara", "Tuma ukumbusho wa maandishi kwa upole ukitaja nambari na kiasi",
          "Fuatilia kwa notisi thabiti yenye tarehe wazi", "Hifadhi kumbukumbu na utafute ushauri wa kisheria ikiwa bado haijalipwa"])},
]

TEXT = {
 "en": {"unknown": "I do not have verified information on that. Please check an official source or ask a labour officer or advocate. Try one of the suggested questions.",
        "disclaimer": "General information only, not professional legal advice. Laws change; check the official source.",
        "checked": "Source last checked", "no_source": "No official source is attached to this answer."},
 "sw": {"unknown": "Sina taarifa zilizothibitishwa kuhusu hilo. Tafadhali angalia chanzo rasmi au muulize afisa wa kazi au wakili. Jaribu swali mojawapo lililopendekezwa.",
        "disclaimer": "Taarifa za jumla tu, si ushauri wa kitaalamu wa kisheria. Sheria hubadilika; angalia chanzo rasmi.",
        "checked": "Chanzo kilikaguliwa", "no_source": "Jibu hili halina chanzo rasmi."},
}

STOP = set("what how should the and for are is do can i a an to in on of my be before about basic ni nini na ya wa kwa je gani kazi".split())


def match(message):
    """Return the best topic, or None when nothing is clearly related."""
    words = set(re.findall(r"[a-z']+", message.lower())) - STOP
    for topic in TOPICS:  # exact suggested question
        if message.strip().lower() in (topic["en"][0].lower(), topic["sw"][0].lower()):
            return topic
    # words shared by fewer topics count for more
    keys = [set(t["keywords"].split()) for t in TOPICS]
    scores = [sum(1 / sum(w in k for k in keys) for w in words & mine) for mine in keys]
    best = max(range(len(TOPICS)), key=scores.__getitem__)
    return TOPICS[best] if scores[best] >= 0.5 else None
