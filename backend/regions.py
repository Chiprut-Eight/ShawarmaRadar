import re
import unicodedata

REGIONS = {
    # הצפון (North)
    "חיפה": "north", "haifa": "north",
    "נשר": "north", "nesher": "north",
    "טירת כרמל": "north", "טירת הכרמל": "north", "tirat carmel": "north",
    "קריות": "north", "krayot": "north", "קרית אתא": "north", "קריית אתא": "north", "קרית ביאליק": "north", "קריית ביאליק": "north", "קרית מוצקין": "north", "קריית מוצקין": "north", "קרית ים": "north", "קריית ים": "north", "קרית חיים": "north", "קריית חיים": "north",
    "נצרת": "north", "nazareth": "north", "נוף הגליל": "north",
    "עפולה": "north", "afula": "north",
    "טבריה": "north", "tiberias": "north",
    "צפת": "north", "safed": "north", "tzfat": "north",
    "נהריה": "north", "nahariya": "north",
    "עכו": "north", "acre": "north", "akko": "north",
    "כרמיאל": "north", "karmiel": "north",
    "קרית שמונה": "north", "קריית שמונה": "north", "kiryat shmona": "north",
    "בית שאן": "north", "beit she'an": "north",
    "עוספיא": "north", "עוספיה": "north", "usfiya": "north", "דלית אל כרמל": "north", "דאלית אל כרמל": "north", "daliyat al-karmel": "north",
    "שפרעם": "north", "שפר עמר": "north", "shefa-'amr": "north",
    "טמרה": "north", "tamra": "north", "סכנין": "north", "sakhnin": "north", "סח'נין": "north", "סחנין": "north",
    "כפר יאסיף": "north", "kfar yasif": "north", "ירכא": "north", "yarka": "north", "פקיעין": "north", "peki'in": "north",
    "מג'דל שמס": "north", "majd al-shams": "north", "אום אל פחם": "north", "אום אל-פחם": "north", "umm al-fahm": "north",
    "כפר כנא": "north", "מע'אר": "north", "מג'אר": "north", "מעאר": "north", "מגאר": "north", "עראבה": "north", "כפר מנדא": "north", "מג'ד אל כרום": "north",
    "דיר אל אסד": "north", "דיר אל-אסד": "north", "גדיידה מכר": "north", "ג'דיידה-מכר": "north", "כפר קרע": "north",
    "בענה": "north", "ביענה": "north", "אל בענה": "north", "bi'ina": "north", "biina": "north",
    "זרזיר": "north", "zarzir": "north",
    "רמת ישי": "north", "ramat yishai": "north",
    "מעיליא": "north", "מיעיליא": "north", "miilya": "north",
    "טורעאן": "north", "תורעאן": "north", "turan": "north",
    "עילבון": "north", "eilabun": "north",
    "שלומי": "north", "shlomi": "north",
    "קצרין": "north", "katzrin": "north",
    "גוליס": "north", "ג'וליס": "north", "julis": "north",
    
    # מרכז (Center)
    "תל אביב": "center", "תל אביב-יפו": "center", "tel aviv": "center", "tel aviv-yafo": "center", "tlv": "center",
    "ירושלים": "center", "jerusalem": "center", "מבשרת ציון": "center", "אבו גוש": "center",
    "רמת גן": "center", "ramat gan": "center",
    "גבעתיים": "center", "givatayim": "center",
    "חולון": "center", "holon": "center", "אזור": "center", "azor": "center",
    "בת ים": "center", "bat yam": "center",
    "פתח תקווה": "center", "petah tikva": "center", "פתח תקוה": "center",
    "בני ברק": "center", "bnei brak": "center",
    "קרית אונו": "center", "קריית אונו": "center", "kiryat ono": "center",
    "אור יהודה": "center", "or yehuda": "center",
    "יהוד": "center", "יהוד מונוסון": "center", "יהוד-מונוסון": "center",
    "ראש העין": "center", "rosh haayin": "center", "גבעת שמואל": "center",
    
    # השרון (Sharon)
    "נתניה": "sharon", "netanya": "sharon",
    "הרצליה": "sharon", "herzliya": "sharon",
    "כפר סבא": "sharon", "kfar saba": "sharon",
    "רעננה": "sharon", "ra'anana": "sharon", "raanana": "sharon",
    "הוד השרון": "sharon", "hod hasharon": "sharon",
    "רמת השרון": "sharon", "ramat hasharon": "sharon",
    "טייבה": "sharon", "tayibe": "sharon",
    "טירה": "sharon", "tira": "sharon",
    "כפר קאסם": "sharon", "kfar qasim": "sharon",
    "קלנסווה": "sharon", "qalansawe": "sharon",
    "חדרה": "sharon", "hadera": "sharon",
    "כפר יונה": "sharon", "kfar yona": "sharon",
    "פרדס חנה": "sharon", "פרדס חנה כרכור": "sharon", "פרדס חנה-כרכור": "sharon",
    "חריש": "sharon", "harish": "sharon",
    "אבן יהודה": "sharon", "even yehuda": "sharon",
    "בני דרור": "sharon", "bnei dror": "sharon",
    "באקה אל גרביה": "sharon", "באקה אל ערביה": "sharon", "באקה אל-ע'רביה": "sharon",
    "באקה אל גרבייה": "sharon", "באקה אל ערבייה": "sharon", "baqa al gharbiyye": "sharon",
    "צורן": "sharon", "קדימה צורן": "sharon", "tzoran": "sharon", "kadima tzoran": "sharon",
    "גלגוליה": "sharon", "ג'לג'וליה": "sharon", "משמר השרון": "sharon",
    
    # השפלה (Shfela)
    "ראשון לציון": "shfela", "rishon lezion": "shfela",
    "רחובות": "shfela", "rehovot": "shfela",
    "לוד": "shfela", "lod": "shfela",
    "רמלה": "shfela", "ramla": "shfela",
    "נס ציונה": "shfela", "ness ziona": "shfela",
    "יבנה": "shfela", "yavne": "shfela",
    "מודיעין": "shfela", "modi'in": "shfela", "מודיעין-מכבים-רעות": "shfela",
    "באר יעקב": "shfela", "beer yaakov": "shfela",
    "גדרה": "shfela", "מזכרת בתיה": "shfela", "קרית עקרון": "shfela", "קריית עקרון": "shfela",
    
    # הדרום (South)
    "אשדוד": "south", "ashdod": "south",
    "גן יבנה": "south", "gan yavne": "south",
    "קרית מלאכי": "south", "קריית מלאכי": "south", "kiryat malakhi": "south",
    "אשקלון": "south", "ashkelon": "south",
    "באר שבע": "south", "beer sheva": "south", "be'er sheva": "south",
    "רהט": "south", "rahat": "south",
    "אילת": "south", "eilat": "south",
    "נתיבות": "south", "netivot": "south",
    "שדרות": "south", "sderot": "south",
    "ערד": "south", "arad": "south",
    "קרית גת": "south", "kiryat gat": "south",
    "דימונה": "south", "dimona": "south",
    "אופקים": "south", "ofakim": "south",
    "ירוחם": "south", "yeruham": "south"
}

from typing import Optional

def get_region_by_city(city_name: str) -> Optional[str]:
    if not city_name:
        return None
    
    normalized = city_name.strip()
    normalized = ''.join(ch for ch in normalized if unicodedata.category(ch) != 'Cf')
    normalized = re.sub(r'[\'\"׳״\u2018\u2019\u201C\u201D]', '', normalized)
    normalized = normalized.replace('-', ' ')
    normalized = re.sub(r'\s+', ' ', normalized).strip().lower()
    
    return REGIONS.get(normalized)
