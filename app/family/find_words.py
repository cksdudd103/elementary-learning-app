"""찾아서 찍기 단어 세트. COCO-SSD가 기기 안에서 알아볼 수 있는 물건만 넣습니다."""

WORD_SETS = [
    {
        "id": "kitchen",
        "title": "부엌 물건",
        "words": [
            {"en": "cup", "ko": "컵", "labels": ["cup"]},
            {"en": "bottle", "ko": "병", "labels": ["bottle"]},
            {"en": "spoon", "ko": "숟가락", "labels": ["spoon"]},
            {"en": "bowl", "ko": "그릇", "labels": ["bowl"]},
            {"en": "banana", "ko": "바나나", "labels": ["banana"]},
            {"en": "apple", "ko": "사과", "labels": ["apple"]},
        ],
    },
    {
        "id": "home",
        "title": "우리집 물건",
        "words": [
            {"en": "chair", "ko": "의자", "labels": ["chair"]},
            {"en": "book", "ko": "책", "labels": ["book"]},
            {"en": "clock", "ko": "시계", "labels": ["clock"]},
            {"en": "tv", "ko": "텔레비전", "labels": ["tv"]},
            {"en": "bed", "ko": "침대", "labels": ["bed"]},
            {"en": "couch", "ko": "소파", "labels": ["couch"]},
        ],
    },
    {
        "id": "play",
        "title": "놀이 물건",
        "words": [
            {"en": "ball", "ko": "공", "labels": ["sports ball"]},
            {"en": "teddy bear", "ko": "곰인형", "labels": ["teddy bear"]},
            {"en": "kite", "ko": "연", "labels": ["kite"]},
            {"en": "book", "ko": "책", "labels": ["book"]},
            {"en": "cup", "ko": "컵", "labels": ["cup"]},
            {"en": "chair", "ko": "의자", "labels": ["chair"]},
        ],
    },
]


def set_by_id(set_id):
    for item in WORD_SETS:
        if item["id"] == set_id:
            return item
    return None


def summaries():
    return [{"id": item["id"], "title": item["title"], "words": [w["en"] for w in item["words"]]} for item in WORD_SETS]
