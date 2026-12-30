"""초등 저학년용 영어 동요·동화·대화.

가사는 저작권이 끝난 마더구스이고, 동화는 전래 이야기를 짧게 다시 썼으며,
대화는 직접 만든 내용입니다. 소리는 브라우저 TTS를 기본으로 하고,
나중에 audio_url / video_url 파일을 붙일 수 있습니다.
"""

SONGS = [
    {
        "id": "song-twinkle",
        "kind": "song",
        "title": "Twinkle, Twinkle, Little Star",
        "title_ko": "반짝반짝 작은 별",
        "level": "초1~2",
        "source_note": "Jane Taylor, 1806. 저작권 만료.",
        "audio_url": None,
        "video_url": None,
        "melody": {
            "type": "synth",
            "tempo": 100,
            "notes": ["C4", "C4", "G4", "G4", "A4", "A4", "G4", "F4", "F4", "E4", "E4", "D4", "D4", "C4"],
        },
        "scene": "star",
        "lines": [
            {"en": "Twinkle, twinkle, little star,", "ko": "반짝반짝 작은 별"},
            {"en": "How I wonder what you are!", "ko": "넌 도대체 무엇이니?"},
            {"en": "Up above the world so high,", "ko": "세상 저 높이 위에서"},
            {"en": "Like a diamond in the sky.", "ko": "하늘의 다이아몬드처럼"},
            {"en": "Twinkle, twinkle, little star,", "ko": "반짝반짝 작은 별"},
            {"en": "How I wonder what you are!", "ko": "넌 도대체 무엇이니?"},
        ],
        "words": {
            "twinkle": "반짝이다",
            "star": "별",
            "wonder": "궁금하다",
            "diamond": "다이아몬드",
            "sky": "하늘",
        },
        "quiz": [
            {"id": "s1q1", "type": "choice", "prompt": "노래에 나오는 것은 무엇인가요?", "options": ["little star", "little dog", "little bus"], "answer": "little star"},
            {"id": "s1q2", "type": "blank", "prompt": "Twinkle, twinkle, little ____.", "answer": "star"},
            {"id": "s1q3", "type": "listen", "prompt": "들은 문장을 고르세요.", "speak": "Like a diamond in the sky.", "options": ["Like a diamond in the sky.", "Like a rabbit in the sun.", "Like a cookie on the plate."], "answer": "Like a diamond in the sky."},
        ],
    },
    {
        "id": "song-baa",
        "kind": "song",
        "title": "Baa, Baa, Black Sheep",
        "title_ko": "바바 검은 양",
        "level": "초1~2",
        "source_note": "Traditional Mother Goose. 저작권 만료.",
        "audio_url": None,
        "video_url": None,
        "melody": {
            "type": "synth",
            "tempo": 108,
            "notes": ["C4", "C4", "G4", "G4", "A4", "A4", "A4", "G4", "F4", "F4", "E4", "E4", "D4", "D4", "C4"],
        },
        "scene": "sheep",
        "lines": [
            {"en": "Baa, baa, black sheep,", "ko": "바바, 검은 양아"},
            {"en": "Have you any wool?", "ko": "털이 있니?"},
            {"en": "Yes sir, yes sir,", "ko": "네, 그렇고말고요"},
            {"en": "Three bags full.", "ko": "세 자루나 있어요"},
            {"en": "One for the master,", "ko": "한 자루는 주인님"},
            {"en": "One for the dame,", "ko": "한 자루는 아주머니"},
            {"en": "And one for the little boy", "ko": "그리고 한 자루는 작은 아이"},
            {"en": "Who lives down the lane.", "ko": "골목에 사는 아이 거예요"},
        ],
        "words": {
            "sheep": "양",
            "wool": "양털",
            "bags": "자루",
            "master": "주인",
            "lane": "골목",
        },
        "quiz": [
            {"id": "s2q1", "type": "choice", "prompt": "양이 가진 것은 무엇인가요?", "options": ["wool", "milk", "cake"], "answer": "wool"},
            {"id": "s2q2", "type": "blank", "prompt": "Three ____ full.", "answer": "bags"},
            {"id": "s2q3", "type": "listen", "prompt": "들은 문장을 고르세요.", "speak": "Have you any wool?", "options": ["Have you any wool?", "Have you any milk?", "Have you any bread?"], "answer": "Have you any wool?"},
        ],
    },
    {
        "id": "song-humpty",
        "kind": "song",
        "title": "Humpty Dumpty",
        "title_ko": "험티 덤티",
        "level": "초1~2",
        "source_note": "Traditional Mother Goose. 저작권 만료.",
        "audio_url": None,
        "video_url": None,
        "melody": {
            "type": "synth",
            "tempo": 104,
            "notes": ["G4", "E4", "G4", "E4", "C4", "D4", "E4", "F4", "G4", "G4", "G4"],
        },
        "scene": "egg",
        "lines": [
            {"en": "Humpty Dumpty sat on a wall.", "ko": "험티 덤티가 담에 앉았어요"},
            {"en": "Humpty Dumpty had a great fall.", "ko": "험티 덤티가 크게 떨어졌어요"},
            {"en": "All the king's horses and all the king's men", "ko": "임금님 말과 신하들이"},
            {"en": "Couldn't put Humpty together again.", "ko": "험티를 다시 붙이지 못했어요"},
        ],
        "words": {
            "wall": "담, 벽",
            "fall": "떨어지다",
            "king": "임금",
            "horses": "말들",
            "together": "함께, 다시 붙여",
        },
        "quiz": [
            {"id": "s3q1", "type": "choice", "prompt": "험티 덤티는 어디에 앉았나요?", "options": ["a wall", "a bed", "a boat"], "answer": "a wall"},
            {"id": "s3q2", "type": "blank", "prompt": "Humpty Dumpty had a great ____.", "answer": "fall"},
            {"id": "s3q3", "type": "listen", "prompt": "들은 문장을 고르세요.", "speak": "Humpty Dumpty sat on a wall.", "options": ["Humpty Dumpty sat on a wall.", "Humpty Dumpty sat on a hill.", "Humpty Dumpty ran to school."], "answer": "Humpty Dumpty sat on a wall."},
        ],
    },
]

TALES = [
    {
        "id": "tale-lion-mouse",
        "kind": "tale",
        "title": "The Lion and the Mouse",
        "title_ko": "사자와 생쥐",
        "level": "초1~3",
        "source_note": "Aesop fable, public domain retelling.",
        "audio_url": None,
        "video_url": None,
        "pages": [
            {"scene": "lion-sleep", "en": "A big lion is sleeping under a tree.", "ko": "큰 사자가 나무 아래에서 잠을 자고 있어요.", "words": {"lion": "사자", "sleeping": "잠자는", "tree": "나무"}},
            {"scene": "mouse-run", "en": "A little mouse runs across the lion's nose.", "ko": "작은 생쥐가 사자 코 위를 달려가요.", "words": {"mouse": "생쥐", "runs": "달려요", "nose": "코"}},
            {"scene": "lion-angry", "en": "The lion wakes up and catches the mouse.", "ko": "사자가 일어나 생쥐를 잡아요.", "words": {"wakes": "일어나요", "catches": "잡아요"}},
            {"scene": "mouse-please", "en": "Please let me go. I can help you someday.", "ko": "제발 보내 주세요. 언젠가 도와드릴게요.", "words": {"help": "돕다", "someday": "언젠가"}},
            {"scene": "lion-laugh", "en": "The lion laughs, but he lets the mouse go.", "ko": "사자는 웃지만 생쥐를 보내 줘요.", "words": {"laughs": "웃어요", "lets": "보내 줘요"}},
            {"scene": "lion-net", "en": "Later the lion is caught in a net.", "ko": "나중에 사자가 그물에 걸려요.", "words": {"net": "그물", "caught": "걸린"}},
            {"scene": "mouse-bite", "en": "The mouse bites the net and sets the lion free.", "ko": "생쥐가 그물을 물어 사자를 풀어 줘요.", "words": {"bites": "물어요", "free": "자유롭게"}},
            {"scene": "friends", "en": "A little friend can help a big friend.", "ko": "작은 친구도 큰 친구를 도울 수 있어요.", "words": {"friend": "친구", "little": "작은"}},
        ],
        "quiz": [
            {"id": "t1q1", "type": "choice", "prompt": "누가 잠을 자고 있었나요?", "options": ["lion", "mouse", "bird"], "answer": "lion"},
            {"id": "t1q2", "type": "choice", "prompt": "생쥐는 사자를 어떻게 도왔나요?", "options": ["bites the net", "brings food", "sings a song"], "answer": "bites the net"},
            {"id": "t1q3", "type": "order", "prompt": "이야기 순서를 맞춰 보세요.", "items": ["The lion is sleeping.", "The mouse runs on the lion.", "The mouse sets the lion free."], "answer": ["The lion is sleeping.", "The mouse runs on the lion.", "The mouse sets the lion free."]},
        ],
    },
    {
        "id": "tale-tortoise-hare",
        "kind": "tale",
        "title": "The Tortoise and the Hare",
        "title_ko": "토끼와 거북이",
        "level": "초1~3",
        "source_note": "Aesop fable, public domain retelling.",
        "audio_url": None,
        "video_url": None,
        "pages": [
            {"scene": "hare-boast", "en": "A hare laughs at a slow tortoise.", "ko": "토끼가 느린 거북이를 보고 웃어요.", "words": {"hare": "토끼", "slow": "느린", "tortoise": "거북이"}},
            {"scene": "race-start", "en": "They start a race to the big tree.", "ko": "둘은 큰 나무까지 달리기를 시작해요.", "words": {"race": "달리기", "start": "시작하다"}},
            {"scene": "hare-fast", "en": "The hare runs very fast and goes far ahead.", "ko": "토끼가 아주 빨리 달려 멀리 앞서가요.", "words": {"fast": "빠른", "ahead": "앞에"}},
            {"scene": "hare-sleep", "en": "The hare sits down and falls asleep.", "ko": "토끼가 앉아서 잠이 들어요.", "words": {"sits": "앉아요", "asleep": "잠든"}},
            {"scene": "tortoise-walk", "en": "The tortoise walks on, step by step.", "ko": "거북이는 한 걸음씩 계속 걸어요.", "words": {"walks": "걸어요", "step": "걸음"}},
            {"scene": "tortoise-win", "en": "The tortoise reaches the tree first.", "ko": "거북이가 나무에 먼저 도착해요.", "words": {"reaches": "도착해요", "first": "먼저"}},
            {"scene": "hare-late", "en": "The hare wakes up, but it is too late.", "ko": "토끼가 일어나지만 이미 늦었어요.", "words": {"late": "늦은", "wakes": "일어나요"}},
            {"scene": "slow-steady", "en": "Slow and steady wins the race.", "ko": "느려도 꾸준하면 이길 수 있어요.", "words": {"steady": "꾸준한", "wins": "이겨요"}},
        ],
        "quiz": [
            {"id": "t2q1", "type": "choice", "prompt": "누가 중간에 잠이 들었나요?", "options": ["hare", "tortoise", "tree"], "answer": "hare"},
            {"id": "t2q2", "type": "choice", "prompt": "누가 먼저 도착했나요?", "options": ["tortoise", "hare", "lion"], "answer": "tortoise"},
            {"id": "t2q3", "type": "order", "prompt": "이야기 순서를 맞춰 보세요.", "items": ["They start a race.", "The hare falls asleep.", "The tortoise reaches the tree first."], "answer": ["They start a race.", "The hare falls asleep.", "The tortoise reaches the tree first."]},
        ],
    },
    {
        "id": "tale-cry-wolf",
        "kind": "tale",
        "title": "The Boy Who Cried Wolf",
        "title_ko": "양치기 소년",
        "level": "초2~3",
        "source_note": "Aesop fable, public domain retelling.",
        "audio_url": None,
        "video_url": None,
        "pages": [
            {"scene": "boy-sheep", "en": "A boy watches sheep on a green hill.", "ko": "소년이 푸른 언덕에서 양을 지켜요.", "words": {"boy": "소년", "watches": "지켜요", "hill": "언덕"}},
            {"scene": "boy-bored", "en": "He is bored, so he cries, Wolf! Wolf!", "ko": "심심한 소년은 늑대다! 하고 소리쳐요.", "words": {"bored": "심심한", "cries": "소리쳐요", "wolf": "늑대"}},
            {"scene": "people-run", "en": "The people run up the hill to help him.", "ko": "사람들이 도우러 언덕으로 달려와요.", "words": {"people": "사람들", "help": "돕다"}},
            {"scene": "no-wolf", "en": "There is no wolf. The boy laughs.", "ko": "늑대는 없어요. 소년은 웃어요.", "words": {"laughs": "웃어요"}},
            {"scene": "again", "en": "He cries Wolf again, and the people come again.", "ko": "소년이 또 소리치자 사람들이 또 와요.", "words": {"again": "다시"}},
            {"scene": "real-wolf", "en": "Then a real wolf comes to the sheep.", "ko": "그때 진짜 늑대가 양에게 다가와요.", "words": {"real": "진짜의", "comes": "와요"}},
            {"scene": "nobody", "en": "The boy cries for help, but nobody comes.", "ko": "소년이 도와 달라고 외치지만 아무도 오지 않아요.", "words": {"nobody": "아무도", "help": "도움"}},
            {"scene": "truth", "en": "If you always lie, people will not believe you.", "ko": "늘 거짓말을 하면 사람들이 믿지 않아요.", "words": {"lie": "거짓말", "believe": "믿다"}},
        ],
        "quiz": [
            {"id": "t3q1", "type": "choice", "prompt": "소년은 무엇을 지키고 있었나요?", "options": ["sheep", "cars", "books"], "answer": "sheep"},
            {"id": "t3q2", "type": "choice", "prompt": "진짜 늑대가 왔을 때 사람들은 어떻게 했나요?", "options": ["nobody comes", "they sing", "they sleep"], "answer": "nobody comes"},
            {"id": "t3q3", "type": "order", "prompt": "이야기 순서를 맞춰 보세요.", "items": ["The boy cries, Wolf!", "The people run to help.", "A real wolf comes."], "answer": ["The boy cries, Wolf!", "The people run to help.", "A real wolf comes."]},
        ],
    },
]

DIALOGUES = [
    {
        "id": "dlg-hello",
        "kind": "dialogue",
        "title": "Hello at School",
        "title_ko": "학교에서 인사하기",
        "level": "초1~2",
        "place": "school",
        "audio_url": None,
        "video_url": None,
        "characters": [{"id": "a", "name": "Mina", "role_ko": "미나"}, {"id": "b", "name": "Jun", "role_ko": "준"}],
        "child_role": "b",
        "lines": [
            {"speaker": "a", "en": "Hello! I am Mina.", "ko": "안녕! 나는 미나야."},
            {"speaker": "b", "en": "Hi, Mina. I am Jun.", "ko": "안녕, 미나. 나는 준이야."},
            {"speaker": "a", "en": "Nice to meet you.", "ko": "만나서 반가워."},
            {"speaker": "b", "en": "Nice to meet you, too.", "ko": "나도 만나서 반가워."},
        ],
        "choices": {
            "Hi, Mina. I am Jun.": ["Hi, Mina. I am Jun.", "I want a cake.", "The bus is red."],
            "Nice to meet you, too.": ["Nice to meet you, too.", "Close the door.", "It is a cat."],
        },
    },
    {
        "id": "dlg-shop",
        "kind": "dialogue",
        "title": "At the Shop",
        "title_ko": "가게에서",
        "level": "초1~3",
        "place": "shop",
        "audio_url": None,
        "video_url": None,
        "characters": [{"id": "a", "name": "Clerk", "role_ko": "점원"}, {"id": "b", "name": "Hana", "role_ko": "하나"}],
        "child_role": "b",
        "lines": [
            {"speaker": "a", "en": "Hello! Can I help you?", "ko": "안녕하세요! 무엇을 도와드릴까요?"},
            {"speaker": "b", "en": "An apple, please.", "ko": "사과 하나 주세요."},
            {"speaker": "a", "en": "Here you are.", "ko": "여기 있어요."},
            {"speaker": "b", "en": "Thank you.", "ko": "감사합니다."},
        ],
        "choices": {
            "An apple, please.": ["An apple, please.", "I am a pencil.", "Good night, sun."],
            "Thank you.": ["Thank you.", "Sit down, tree.", "The milk is a hat."],
        },
    },
    {
        "id": "dlg-class",
        "kind": "dialogue",
        "title": "In the Classroom",
        "title_ko": "교실에서",
        "level": "초1~3",
        "place": "classroom",
        "audio_url": None,
        "video_url": None,
        "characters": [{"id": "a", "name": "Teacher", "role_ko": "선생님"}, {"id": "b", "name": "Sora", "role_ko": "소라"}],
        "child_role": "b",
        "lines": [
            {"speaker": "a", "en": "Good morning, class.", "ko": "좋은 아침이에요, 여러분."},
            {"speaker": "b", "en": "Good morning, teacher.", "ko": "좋은 아침이에요, 선생님."},
            {"speaker": "a", "en": "Please open your book.", "ko": "책을 펴 주세요."},
            {"speaker": "b", "en": "Yes, I can open my book.", "ko": "네, 책을 펼게요."},
        ],
        "choices": {
            "Good morning, teacher.": ["Good morning, teacher.", "I see a frog.", "The cake is blue."],
            "Yes, I can open my book.": ["Yes, I can open my book.", "The moon is a bus.", "I eat my shoes."],
        },
    },
    {
        "id": "dlg-home",
        "kind": "dialogue",
        "title": "Breakfast at Home",
        "title_ko": "집에서 아침 먹기",
        "level": "초1~2",
        "place": "home",
        "audio_url": None,
        "video_url": None,
        "characters": [{"id": "a", "name": "Mom", "role_ko": "엄마"}, {"id": "b", "name": "Leo", "role_ko": "레오"}],
        "child_role": "b",
        "lines": [
            {"speaker": "a", "en": "Good morning, Leo.", "ko": "좋은 아침, 레오."},
            {"speaker": "b", "en": "Good morning, Mom.", "ko": "좋은 아침, 엄마."},
            {"speaker": "a", "en": "Do you want milk?", "ko": "우유 마실래?"},
            {"speaker": "b", "en": "Yes, please.", "ko": "네, 주세요."},
        ],
        "choices": {
            "Good morning, Mom.": ["Good morning, Mom.", "The dog is a cup.", "Open the sky."],
            "Yes, please.": ["Yes, please.", "I am a window.", "Run, banana."],
        },
    },
    {
        "id": "dlg-park",
        "kind": "dialogue",
        "title": "At the Park",
        "title_ko": "공원에서",
        "level": "초1~3",
        "place": "park",
        "audio_url": None,
        "video_url": None,
        "characters": [{"id": "a", "name": "Nuri", "role_ko": "누리"}, {"id": "b", "name": "Omar", "role_ko": "오마르"}],
        "child_role": "b",
        "lines": [
            {"speaker": "a", "en": "Let's play ball!", "ko": "공놀이 하자!"},
            {"speaker": "b", "en": "Yes! I like ball.", "ko": "좋아! 나 공놀이 좋아해."},
            {"speaker": "a", "en": "Catch the ball!", "ko": "공을 받아!"},
            {"speaker": "b", "en": "I got it!", "ko": "받았다!"},
        ],
        "choices": {
            "Yes! I like ball.": ["Yes! I like ball.", "The book is sleepy.", "I drink a chair."],
            "I got it!": ["I got it!", "The cloud is a spoon.", "Sing, table."],
        },
    },
]


def all_lessons():
    return SONGS + TALES + DIALOGUES


def lesson_by_id(lesson_id):
    for lesson in all_lessons():
        if lesson["id"] == lesson_id:
            return lesson
    return None


def lesson_summaries():
    rows = []
    for lesson in all_lessons():
        rows.append({
            "id": lesson["id"],
            "kind": lesson["kind"],
            "title": lesson["title"],
            "title_ko": lesson["title_ko"],
            "level": lesson["level"],
            "source_note": lesson["source_note"] if "source_note" in lesson else "자체 작성 대화",
        })
    return rows


def public_lesson(lesson, hide_answers=True):
    payload = dict(lesson)
    if hide_answers:
        if payload.get("quiz"):
            quiz = []
            for item in payload["quiz"]:
                row = {k: v for k, v in item.items() if k != "answer"}
                quiz.append(row)
            payload["quiz"] = quiz
        if payload.get("kind") == "dialogue":
            payload["choices"] = payload.get("choices") or {}
    return payload


def grade_english(lesson, answers):
    answers = answers or {}
    results = {}
    score = 0
    max_score = 0
    if lesson["kind"] in {"song", "tale"}:
        for item in lesson.get("quiz") or []:
            max_score += 10
            given = answers.get(item["id"])
            expected = item["answer"]
            if item["type"] == "order":
                ok = list(given or []) == list(expected)
            else:
                ok = str(given or "").strip().lower() == str(expected).strip().lower()
            results[item["id"]] = {
                "is_correct": ok,
                "student_answer": given,
                "correct_answer": expected,
                "score": 10 if ok else 0,
            }
            if ok:
                score += 10
    else:
        child_role = lesson.get("child_role")
        for index, line in enumerate(lesson.get("lines") or []):
            if line.get("speaker") != child_role:
                continue
            qid = f"line-{index}"
            max_score += 10
            given = answers.get(qid) or ""
            expected = line["en"]
            ok = _similar(given, expected)
            results[qid] = {
                "is_correct": ok,
                "student_answer": given,
                "correct_answer": expected,
                "score": 10 if ok else 0,
            }
            if ok:
                score += 10
    percent = round(score / max_score * 100) if max_score else 0
    return {"results": results, "score": score, "max_score": max_score, "percent": percent}


def _similar(given, expected):
    def norm(text):
        return "".join(ch.lower() for ch in str(text) if ch.isalnum() or ch.isspace()).split()

    return norm(given) == norm(expected) or (norm(expected) and set(norm(expected)).issubset(set(norm(given))))
