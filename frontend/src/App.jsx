import { useEffect, useMemo, useState } from "react";
import { api, get, post, postForm, put } from "./api.js";
import FindSnap from "./FindSnap.jsx";
import {
  ChildToday,
  Diagnostic,
  DictationForm,
  DictationGrade,
  DictationPlay,
  MathChallenge,
  ParentHabits,
  ReviewSolve,
  SettingsForm,
  TracePad,
  WeeklyReport,
  loadTodayBundle,
} from "./Habits.jsx";
import InkCanvas from "./InkCanvas.jsx";
import PdfPage from "./PdfPage.jsx";
import { canRecognize, playMelody, recognizeOnce, speak } from "./speech.js";

const apiDelete = (path) => api(path, { method: "DELETE" });

const SUBJECTS = [
  ["math", "수학"],
  ["korean", "국어"],
  ["english", "영어"],
  ["social", "사회"],
];

function minutes(seconds) {
  const value = Math.round((seconds || 0) / 60);
  return `${value}분`;
}

function findStatusName(status) {
  return {
    todo: "아직 안 함",
    found: "찾음",
    needs_parent: "부모님 확인",
    retry: "다시 찍기",
    checked: "확인 끝",
  }[status] || status;
}

function statusName(status) {
  return {
    assigned: "아직 안 품",
    in_progress: "푸는 중",
    submitted: "제출함",
    needs_review: "채점 기다림",
    graded: "채점 끝",
    done: "끝",
  }[status] || status;
}

export default function App() {
  const [session, setSession] = useState(null);
  const [screen, setScreen] = useState("boot");
  const [error, setError] = useState("");
  const [home, setHome] = useState(null);
  const [childHome, setChildHome] = useState(null);
  const [assignment, setAssignment] = useState(null);
  const [english, setEnglish] = useState(null);
  const [progress, setProgress] = useState(null);
  const [lessons, setLessons] = useState([]);
  const [findSets, setFindSets] = useState([]);
  const [hunt, setHunt] = useState(null);
  const [todayBundle, setTodayBundle] = useState(null);
  const [review, setReview] = useState(null);
  const [dictation, setDictation] = useState(null);
  const [weekly, setWeekly] = useState(null);
  const [diagnostic, setDiagnostic] = useState(null);

  async function refreshSession() {
    const data = await get("/api/session");
    setSession(data);
    return data;
  }

  useEffect(() => {
    refreshSession()
      .then((data) => {
        if (data.user.role === "parent" && !data.child_mode) setScreen("parent");
        else setScreen("child-home");
      })
      .catch(() => {
        window.location.href = "/auth/login";
      });
  }, []);

  useEffect(() => {
    if (screen === "parent") {
      get("/api/parent/home").then(setHome).catch((err) => setError(err.message));
    }
    if (screen === "child-home") {
      Promise.all([get("/api/child/assignments"), get("/api/child/english"), get("/api/child/find"), loadTodayBundle()])
        .then(([work, eng, find, today]) => {
          setChildHome({ ...work, english: eng.assignments, hunts: find.hunts });
          setTodayBundle(today);
        })
        .catch((err) => setError(err.message));
    }
    if (screen === "english-pick") {
      get("/api/parent/english/lessons").then((data) => setLessons(data.lessons)).catch((err) => setError(err.message));
    }
    if (screen === "find-pick") {
      get("/api/parent/find/sets").then((data) => setFindSets(data.sets)).catch((err) => setError(err.message));
    }
  }, [screen]);

  if (!session) return <div className="wrap"><p>불러오는 중...</p></div>;

  return (
    <div className="app">
      <header className="top">
        <strong>하루쑥쑥</strong>
        <span>{session.child_mode ? `${session.child_mode.name} 공부` : `${session.user.name} 학부모`}</span>
        <div className="top-actions">
          {session.user.role === "parent" && !session.child_mode && (
            <button type="button" onClick={async () => { await refreshSession(); setScreen("child-pick"); }}>아이 화면</button>
          )}
          {session.child_mode && session.user.role === "parent" && (
            <button type="button" onClick={async () => { await post("/api/child/leave"); await refreshSession(); setScreen("parent"); }}>학부모로</button>
          )}
          <a href="/parent/">기존 홈</a>
        </div>
      </header>
      {error && <p className="error">{error}</p>}
      {screen === "parent" && home && (
        <ParentHome
          home={home}
          onAdd={() => setScreen("child-new")}
          onMake={() => setScreen("make")}
          onEnglish={() => setScreen("english-pick")}
          onFind={() => setScreen("find-pick")}
          onFindReview={(id) => get("/api/parent/home").then((data) => { setHome(data); setHunt((data.find_recent || []).find((item) => item.id === id)); setScreen("find-review"); })}
          onChild={(id) => get(`/api/parent/children/${id}/progress`).then((data) => { setProgress(data); setScreen("progress"); })}
          onReview={(id) => get(`/api/parent/assignments/${id}`).then((data) => { setAssignment(data.assignment); setScreen("grade"); })}
          onSettings={() => setScreen("settings")}
          onDictation={() => setScreen("dictation-make")}
          onWeekly={() => {
            const child = home.children[0];
            if (child) get(`/api/parent/children/${child.id}/weekly`).then((data) => { setWeekly(data); setScreen("weekly"); });
          }}
          onDictationGrade={(id) => get(`/api/parent/dictation/${id}`).then((data) => { setDictation(data.dictation); setScreen("dictation-grade"); })}
          onReward={async (id, decision) => { await post(`/api/parent/rewards/${id}/decide`, { decision }); setScreen("parent"); get("/api/parent/home").then(setHome); }}
        />
      )}
      {screen === "settings" && home && <SettingsForm childrenList={home.children} onDone={() => setScreen("parent")} />}
      {screen === "dictation-make" && home && <DictationForm childrenList={home.children} onDone={() => setScreen("parent")} />}
      {screen === "dictation-grade" && dictation && <DictationGrade dictation={dictation} onDone={() => setScreen("parent")} />}
      {screen === "weekly" && weekly && <WeeklyReport report={weekly} onBack={() => setScreen("parent")} />}
      {screen === "child-new" && <ChildForm onDone={async () => { await refreshSession(); setScreen("parent"); }} />}
      {screen === "make" && home && <MakeSheet childrenList={home.children} onDone={() => setScreen("parent")} />}
      {screen === "english-pick" && home && <EnglishPick lessons={lessons} childrenList={home.children} onDone={() => setScreen("parent")} />}
      {screen === "find-pick" && home && <FindPick sets={findSets} childrenList={home.children} onDone={() => setScreen("parent")} />}
      {screen === "find-review" && hunt && <FindReview hunt={hunt} onDone={() => setScreen("parent")} />}
      {screen === "progress" && progress && <ProgressView data={progress} onBack={() => setScreen("parent")} onOpen={(id) => get(`/api/parent/assignments/${id}`).then((data) => { setAssignment(data.assignment); setScreen("grade"); })} />}
      {screen === "grade" && assignment && <GradeView assignment={assignment} onDone={() => setScreen("parent")} />}
      {screen === "child-pick" && <ChildPick childrenList={session.children} onEnter={async () => { await refreshSession(); setScreen("child-home"); }} />}
      {screen === "child-home" && childHome && (
        <ChildHome
          data={childHome}
          today={todayBundle}
          onOpen={(id) => get(`/api/child/assignments/${id}`).then((data) => { setAssignment(data.assignment); setScreen("solve"); })}
          onEnglish={(id) => get(`/api/child/english/${id}`).then((data) => { setEnglish(data.assignment); setScreen("english-play"); })}
          onFind={(id) => get(`/api/child/find/${id}`).then((data) => { setHunt(data.hunt); setScreen("find-play"); })}
          onReview={async (id) => {
            const data = await get("/api/child/reviews");
            setReview((data.reviews || []).find((item) => item.id === id) || data.reviews[0]);
            setScreen("review");
          }}
          onDictation={(id) => get(`/api/child/dictation/${id}`).then((data) => { setDictation(data.dictation); setScreen("dictation-play"); })}
          onTrace={() => setScreen("trace")}
          onChallenge={() => setScreen("challenge")}
          onDiagnostic={() => get("/api/child/diagnostic").then((data) => { setDiagnostic(data); setScreen("diagnostic"); })}
          onComplete={async () => { await post("/api/child/today/complete"); setScreen("child-home"); loadTodayBundle().then(setTodayBundle); }}
          onReward={async () => { try { await post("/api/child/rewards/request"); alert("부모님께 교환을 부탁했어요."); } catch (err) { setError(err.message); } }}
        />
      )}
      {screen === "review" && review && <ReviewSolve review={review} onDone={() => setScreen("child-home")} />}
      {screen === "dictation-play" && dictation && <DictationPlay dictation={dictation} onDone={() => setScreen("child-home")} />}
      {screen === "trace" && <TracePad onDone={() => setScreen("child-home")} />}
      {screen === "challenge" && <MathChallenge habit={todayBundle?.today?.habit} onDone={() => setScreen("child-home")} />}
      {screen === "diagnostic" && diagnostic && <Diagnostic questions={diagnostic.questions} onDone={() => setScreen("child-home")} />}
      {screen === "solve" && assignment && <SolveView assignment={assignment} onDone={() => setScreen("child-home")} />}
      {screen === "english-play" && english && <EnglishPlay assignment={english} onDone={() => setScreen("child-home")} />}
      {screen === "find-play" && hunt && <FindSnap hunt={hunt} onDone={() => setScreen("child-home")} />}
    </div>
  );
}

function ParentHome({ home, onAdd, onMake, onEnglish, onFind, onFindReview, onChild, onReview, onSettings, onDictation, onWeekly, onDictationGrade, onReward }) {
  return (
    <main className="wrap">
      <h1>우리 아이 학습</h1>
      <p className="lead">폰으로 학습지를 내고, 아이가 풀면 결과를 바로 볼 수 있어요.</p>
      <div className="actions">
        <button className="primary" type="button" onClick={onAdd}>아이 등록</button>
        <button className="primary" type="button" onClick={onMake}>학습지 내기</button>
        <button type="button" onClick={onEnglish}>영어 동요·동화</button>
        <button type="button" onClick={onFind}>찾아서 찍기</button>
      </div>
      <ParentHabits home={home} onSettings={onSettings} onDictation={onDictation} onWeekly={onWeekly} onDictationGrade={onDictationGrade} onReward={onReward} />
      {home.pending_reviews?.length > 0 && (
        <section className="card">
          <h2>채점할 필기</h2>
          {home.pending_reviews.map((item) => (
            <button key={item.id} className="row" type="button" onClick={() => onReview(item.id)}>
              {item.child.name} · {item.worksheet.title}
            </button>
          ))}
        </section>
      )}
      <section className="grid">
        {home.children.map((child) => (
          <article key={child.id} className="card">
            <h2>{child.name}</h2>
            <p>초{child.grade_level <= 6 ? child.grade_level : ""}{child.grade_level > 6 ? `중${child.grade_level - 6}` : ""}</p>
            <p>낸 학습지 {child.assigned} · 제출 {child.submitted}</p>
            <p>정답률 {child.accuracy == null ? "-" : `${child.accuracy}%`} · 공부 {minutes(child.study_seconds)}</p>
            <p>오답 {child.wrong_count}개</p>
            <button type="button" onClick={() => onChild(child.id)}>진도 보기</button>
          </article>
        ))}
      </section>
      {home.english_recent?.length > 0 && (
        <section className="card">
          <h2>영어 학습 결과</h2>
          {home.english_recent.map((item) => (
            <p key={item.id}>{item.child.name} · {item.title} · {item.status === "graded" ? `${item.score}/${item.max_score}` : "아직 안 함"}</p>
          ))}
        </section>
      )}
      {home.find_recent?.length > 0 && (
        <section className="card">
          <h2>찾아서 찍기 결과</h2>
          {home.find_recent.map((item) => (
            <button key={item.id} className="row" type="button" onClick={() => onFindReview(item.id)}>
              {item.child.name} · {item.title} · 별 {item.stars}개
            </button>
          ))}
        </section>
      )}
    </main>
  );
}

function ChildForm({ onDone }) {
  const [name, setName] = useState("");
  const [grade, setGrade] = useState(2);
  const [pin, setPin] = useState("");
  const [error, setError] = useState("");
  return (
    <main className="wrap">
      <h1>아이 등록</h1>
      <label>이름<input value={name} onChange={(e) => setName(e.target.value)} /></label>
      <label>학년
        <select value={grade} onChange={(e) => setGrade(Number(e.target.value))}>
          {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((g) => <option key={g} value={g}>{g <= 6 ? `초${g}` : `중${g - 6}`}</option>)}
        </select>
      </label>
      <label>PIN 4자리<input value={pin} onChange={(e) => setPin(e.target.value)} inputMode="numeric" maxLength={4} /></label>
      {error && <p className="error">{error}</p>}
      <button className="primary" type="button" onClick={async () => {
        try {
          await post("/api/parent/children", { name, grade_level: grade, pin });
          onDone();
        } catch (err) { setError(err.message); }
      }}>등록하기</button>
    </main>
  );
}

function MakeSheet({ childrenList, onDone }) {
  const [mode, setMode] = useState("generate");
  const [subject, setSubject] = useState("math");
  const [grade, setGrade] = useState(childrenList[0]?.grade_level || 2);
  const [semester, setSemester] = useState(1);
  const [units, setUnits] = useState([]);
  const [unit, setUnit] = useState("");
  const [count, setCount] = useState(5);
  const [title, setTitle] = useState("");
  const [file, setFile] = useState(null);
  const [picked, setPicked] = useState(childrenList.map((c) => c.id));
  const [error, setError] = useState("");

  useEffect(() => {
    get(`/api/parent/units?subject=${subject}&grade_level=${grade}&semester=${semester}`)
      .then((data) => { setUnits(data.units); setUnit(data.units[0]?.name || ""); })
      .catch((err) => setError(err.message));
  }, [subject, grade, semester]);

  function toggle(id) {
    setPicked((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]);
  }

  return (
    <main className="wrap">
      <h1>학습지 내기</h1>
      <div className="actions">
        <button type="button" className={mode === "generate" ? "primary" : ""} onClick={() => setMode("generate")}>문제 만들기</button>
        <button type="button" className={mode === "pdf" ? "primary" : ""} onClick={() => setMode("pdf")}>PDF 올리기</button>
        <button type="button" className={mode === "photo" ? "primary" : ""} onClick={() => setMode("photo")}>사진 찍기</button>
      </div>
      <label>제목<input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="오늘 학습지" /></label>
      {mode === "generate" && (
        <>
          <label>과목
            <select value={subject} onChange={(e) => setSubject(e.target.value)}>
              {SUBJECTS.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
            </select>
          </label>
          <label>학년
            <select value={grade} onChange={(e) => setGrade(Number(e.target.value))}>
              {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((g) => <option key={g} value={g}>{g}</option>)}
            </select>
          </label>
          <label>학기
            <select value={semester} onChange={(e) => setSemester(Number(e.target.value))}>
              <option value={1}>1학기</option>
              <option value={2}>2학기</option>
            </select>
          </label>
          <label>단원
            <select value={unit} onChange={(e) => setUnit(e.target.value)}>
              {units.map((item) => <option key={item.id} value={item.name}>{item.name}</option>)}
            </select>
          </label>
          <label>문제 수<input type="number" min="1" max="10" value={count} onChange={(e) => setCount(Number(e.target.value))} /></label>
        </>
      )}
      {mode !== "generate" && (
        <label>{mode === "pdf" ? "PDF 파일" : "학습지 사진"}
          <input type="file" accept={mode === "pdf" ? "application/pdf" : "image/*"} capture={mode === "photo" ? "environment" : undefined} onChange={(e) => setFile(e.target.files[0])} />
        </label>
      )}
      <fieldset>
        <legend>누구에게 낼까요?</legend>
        {childrenList.map((child) => (
          <label key={child.id} className="check"><input type="checkbox" checked={picked.includes(child.id)} onChange={() => toggle(child.id)} />{child.name}</label>
        ))}
      </fieldset>
      {error && <p className="error">{error}</p>}
      <button className="primary" type="button" onClick={async () => {
        try {
          if (mode === "generate") {
            await post("/api/parent/worksheets/generate", { subject, grade_level: grade, semester, unit_name: unit, count, title, child_ids: picked });
          } else {
            if (!file) throw new Error("파일을 골라 주세요.");
            const form = new FormData();
            form.append("file", file);
            form.append("title", title || file.name);
            picked.forEach((id) => form.append("child_ids", id));
            await postForm("/api/parent/worksheets/upload", form);
          }
          onDone();
        } catch (err) { setError(err.message); }
      }}>아이에게 내기</button>
    </main>
  );
}

function EnglishPick({ lessons, childrenList, onDone }) {
  const [pickedKids, setPickedKids] = useState(childrenList.map((c) => c.id));
  const [error, setError] = useState("");
  const groups = useMemo(() => ({
    song: lessons.filter((item) => item.kind === "song"),
    tale: lessons.filter((item) => item.kind === "tale"),
    dialogue: lessons.filter((item) => item.kind === "dialogue"),
  }), [lessons]);
  return (
    <main className="wrap">
      <h1>영어 동요 · 동화 · 대화</h1>
      <p className="lead">저작권이 끝난 노래와 이야기, 직접 만든 대화만 넣었습니다.</p>
      {childrenList.map((child) => (
        <label key={child.id} className="check">
          <input type="checkbox" checked={pickedKids.includes(child.id)} onChange={() => setPickedKids((prev) => prev.includes(child.id) ? prev.filter((x) => x !== child.id) : [...prev, child.id])} />
          {child.name}
        </label>
      ))}
      {[["song", "동요"], ["tale", "동화"], ["dialogue", "대화"]].map(([kind, label]) => (
        <section key={kind} className="card">
          <h2>{label}</h2>
          {groups[kind].map((lesson) => (
            <button key={lesson.id} className="row" type="button" onClick={async () => {
              try {
                await post("/api/parent/english/assign", { lesson_id: lesson.id, child_ids: pickedKids });
                onDone();
              } catch (err) { setError(err.message); }
            }}>{lesson.title_ko} · {lesson.title}</button>
          ))}
        </section>
      ))}
      {error && <p className="error">{error}</p>}
    </main>
  );
}

function ProgressView({ data, onBack, onOpen }) {
  return (
    <main className="wrap">
      <button type="button" onClick={onBack}>뒤로</button>
      <h1>{data.child.name} 진도</h1>
      <p>정답률 {data.accuracy == null ? "-" : `${data.accuracy}%`} · 공부 {minutes(data.study_seconds)}</p>
      <section className="card">
        <h2>학습지</h2>
        {data.assignments.map((item) => (
          <button key={item.id} className="row" type="button" onClick={() => onOpen(item.id)}>
            {item.worksheet.title} · {statusName(item.status)} · {item.final_score == null ? "채점 전" : `${item.final_score}/${item.max_score}`}
          </button>
        ))}
      </section>
      <section className="card">
        <h2>오답노트</h2>
        {data.wrong_notes.length === 0 && <p>아직 오답이 없어요.</p>}
        {data.wrong_notes.map((item, index) => (
          <article key={index} className="wrong">
            <strong>{item.prompt}</strong>
            <p>아이 답: {String(item.student_answer || "필기")}</p>
            <p>정답: {item.correct_answer || "학부모 채점"}</p>
            <p>{item.explanation}</p>
          </article>
        ))}
      </section>
      <section className="card">
        <h2>영어 결과</h2>
        {(data.english || []).map((item) => (
          <article key={item.id}>
            <p>{item.title} · {item.status === "graded" ? `${item.score}/${item.max_score}` : "진행 전"}</p>
            {item.recording_url && <audio controls src={item.recording_url} />}
          </article>
        ))}
      </section>
    </main>
  );
}

function ChildPick({ childrenList, onEnter }) {
  const [childId, setChildId] = useState(childrenList[0]?.id || "");
  const [pin, setPin] = useState("");
  const [error, setError] = useState("");
  return (
    <main className="wrap">
      <h1>누구의 공부 시간인가요?</h1>
      <div className="grid">
        {childrenList.map((child) => (
          <button key={child.id} type="button" className={childId === child.id ? "card on" : "card"} onClick={() => setChildId(child.id)}>{child.name}</button>
        ))}
      </div>
      <label>PIN<input value={pin} onChange={(e) => setPin(e.target.value)} inputMode="numeric" maxLength={4} /></label>
      {error && <p className="error">{error}</p>}
      <button className="primary" type="button" onClick={async () => {
        try {
          await post("/api/child/enter", { child_id: childId, pin });
          onEnter();
        } catch (err) { setError(err.message); }
      }}>시작하기</button>
    </main>
  );
}

function ChildHome({ data, today, onOpen, onEnglish, onFind, onReview, onDictation, onTrace, onChallenge, onDiagnostic, onComplete, onReward }) {
  return (
    <main className="wrap">
      <h1>{data.child.name}, 오늘 할 일</h1>
      {today && (
        <ChildToday
          today={today.today}
          dictations={today.dictations}
          onOpen={onOpen}
          onReview={onReview}
          onDictation={onDictation}
          onTrace={onTrace}
          onChallenge={onChallenge}
          onDiagnostic={onDiagnostic}
          onComplete={onComplete}
          onReward={onReward}
        />
      )}
      <section className="card">
        <h2>학습지</h2>
        {data.assignments.map((item) => (
          <button key={item.id} className="row" type="button" onClick={() => onOpen(item.id)}>
            {item.worksheet.title} · {item.status === "graded" ? "결과 보기" : item.status === "needs_review" ? "채점 기다리는 중" : "풀어 보기"}
          </button>
        ))}
      </section>
      <section className="card">
        <h2>영어</h2>
        {(data.english || []).map((item) => (
          <button key={item.id} className="row" type="button" onClick={() => onEnglish(item.id)}>
            {item.title} · {item.status === "graded" ? `${item.score}점` : "시작"}
          </button>
        ))}
      </section>
      <section className="card">
        <h2>찾아서 찍기</h2>
        {(data.hunts || []).map((item) => (
          <button key={item.id} className="row" type="button" onClick={() => onFind(item.id)}>
            {item.title} · 별 {item.stars}개
          </button>
        ))}
      </section>
    </main>
  );
}

function pageBackground(assignment, page) {
  const worksheet = assignment.worksheet;
  if (worksheet.source === "pdf" && worksheet.file_url) {
    return <PdfPage url={worksheet.file_url} page={page} />;
  }
  if (worksheet.source === "photo" && worksheet.file_url) {
    return <img className="photo-page" src={worksheet.file_url} alt={`${page}쪽`} />;
  }
  const question = worksheet.content.questions.find((item) => item.page === page) || worksheet.content.questions[page - 1];
  return (
    <div className="paper">
      <p className="eyebrow">{question?.topic || worksheet.unit_name || "문제"}</p>
      <h2>{question?.number}번</h2>
      <p className="prompt">{question?.prompt}</p>
    </div>
  );
}

function SolveView({ assignment, onDone }) {
  const pages = assignment.worksheet.page_count || assignment.worksheet.content.pages.length || 1;
  const [page, setPage] = useState(1);
  const [answers, setAnswers] = useState(assignment.answers || {});
  const [ink, setInk] = useState(assignment.ink || {});
  const [started] = useState(Date.now());
  const [error, setError] = useState("");
  const question = assignment.worksheet.content.questions.find((item) => item.page === page) || assignment.worksheet.content.questions[page - 1];
  const readOnly = ["submitted", "needs_review", "graded"].includes(assignment.status);

  async function save() {
    const study = Math.round((Date.now() - started) / 1000) + (assignment.study_seconds || 0);
    await put(`/api/child/assignments/${assignment.id}`, { answers, ink, study_seconds: study });
  }

  return (
    <main className="solve">
      <div className="solve-head">
        <button type="button" onClick={onDone}>목록</button>
        <strong>{assignment.worksheet.title}</strong>
        <span>{page}/{pages}</span>
      </div>
      <InkCanvas pageKey={String(page)} ink={ink} onChange={setInk} readOnly={readOnly} background={pageBackground(assignment, page)} />
      {question && (question.type === "choice" || question.type === "write") && !readOnly && (
        <div className="answer-box">
          {question.type === "choice" ? (
            <div className="choices">
              {(question.options || []).map((option) => (
                <button key={option} type="button" className={answers[question.id] === option ? "on" : ""} onClick={() => setAnswers({ ...answers, [question.id]: option })}>{option}</button>
              ))}
            </div>
          ) : (
            <label>답 쓰기<input value={answers[question.id] || ""} onChange={(e) => setAnswers({ ...answers, [question.id]: e.target.value })} /></label>
          )}
        </div>
      )}
      {assignment.status === "graded" && (
        <section className="card">
          <h2>결과 {assignment.final_score}/{assignment.max_score}</h2>
          {assignment.worksheet.content.questions.map((item) => {
            const row = assignment.results[item.id] || {};
            return <p key={item.id}>{item.number}번 {row.is_correct ? "O" : "X"} · 정답 {item.answer} · {item.explanation}</p>;
          })}
        </section>
      )}
      {error && <p className="error">{error}</p>}
      <div className="solve-nav">
        <button type="button" disabled={page <= 1} onClick={() => setPage(page - 1)}>이전</button>
        <button type="button" disabled={page >= pages} onClick={async () => { if (!readOnly) await save(); setPage(page + 1); }}>다음</button>
        {!readOnly && <button className="primary" type="button" onClick={async () => {
          try {
            const study = Math.round((Date.now() - started) / 1000);
            await post(`/api/child/assignments/${assignment.id}/submit`, { answers, ink, study_seconds: study });
            onDone();
          } catch (err) { setError(err.message); }
        }}>제출하기</button>}
      </div>
    </main>
  );
}

function GradeView({ assignment, onDone }) {
  const [page, setPage] = useState(1);
  const [marks, setMarks] = useState({});
  const questions = assignment.worksheet.content.questions;
  return (
    <main className="solve">
      <div className="solve-head">
        <button type="button" onClick={onDone}>뒤로</button>
        <strong>{assignment.child.name} 채점</strong>
      </div>
      <InkCanvas pageKey={String(page)} ink={assignment.ink || {}} onChange={() => {}} readOnly background={pageBackground(assignment, page)} />
      <section className="card">
        {questions.map((question) => {
          const row = assignment.results[question.id] || {};
          return (
            <article key={question.id} className="grade-item">
              <strong>{question.number}번</strong>
              <p>{question.prompt}</p>
              <p>아이 답: {assignment.answers[question.id] || "필기"}</p>
              <p>정답: {question.answer || "필기를 보고 표시"}</p>
              <p>{question.explanation}</p>
              {question.auto_grade ? (
                <p>{row.is_correct ? "자동 채점 O" : "자동 채점 X"}</p>
              ) : (
                <div className="actions">
                  <button type="button" className={marks[question.id]?.mark === "O" ? "primary" : ""} onClick={() => setMarks({ ...marks, [question.id]: { mark: "O" } })}>O</button>
                  <button type="button" className={marks[question.id]?.mark === "X" ? "primary" : ""} onClick={() => setMarks({ ...marks, [question.id]: { mark: "X" } })}>X</button>
                </div>
              )}
            </article>
          );
        })}
      </section>
      <div className="solve-nav">
        <button type="button" disabled={page <= 1} onClick={() => setPage(page - 1)}>이전 쪽</button>
        <button type="button" disabled={page >= (assignment.worksheet.page_count || 1)} onClick={() => setPage(page + 1)}>다음 쪽</button>
        <button className="primary" type="button" onClick={async () => { await post(`/api/parent/assignments/${assignment.id}/grade`, { marks }); onDone(); }}>채점 저장</button>
      </div>
    </main>
  );
}

function EnglishPlay({ assignment, onDone }) {
  const lesson = assignment.lesson;
  const [line, setLine] = useState(0);
  const [page, setPage] = useState(0);
  const [answers, setAnswers] = useState({});
  const [word, setWord] = useState(null);
  const [speakMode, setSpeakMode] = useState(canRecognize() ? "speech" : "choice");
  const [heard, setHeard] = useState("");
  const [recordingUrl, setRecordingUrl] = useState(assignment.recording_url);
  const [error, setError] = useState("");
  const started = useMemo(() => Date.now(), []);

  if (!lesson) return <main className="wrap"><p>학습을 불러오지 못했습니다.</p></main>;

  async function record() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const rec = new MediaRecorder(stream);
    const chunks = [];
    rec.ondataavailable = (event) => chunks.push(event.data);
    rec.start();
    setTimeout(() => rec.stop(), 2500);
    await new Promise((resolve) => { rec.onstop = resolve; });
    stream.getTracks().forEach((track) => track.stop());
    const blob = new Blob(chunks, { type: rec.mimeType || "audio/webm" });
    const form = new FormData();
    form.append("file", blob, "speak.webm");
    const data = await postForm(`/api/child/english/${assignment.id}/recording`, form);
    setRecordingUrl(data.recording_url);
  }

  return (
    <main className="wrap english">
      <button type="button" onClick={onDone}>목록</button>
      <h1>{lesson.title_ko}</h1>
      <p className="lead">{lesson.title}</p>
      {lesson.kind === "song" && (
        <section className="card scene">{lesson.scene === "star" ? "⭐" : lesson.scene === "sheep" ? "🐑" : "🥚"}
          <div className="lyrics">
            {lesson.lines.map((item, index) => (
              <p key={index} className={index === line ? "now" : ""}>{item.en}<small>{item.ko}</small></p>
            ))}
          </div>
          <div className="actions">
            <button className="primary" type="button" onClick={async () => {
              playMelody(lesson.melody);
              for (let i = 0; i < lesson.lines.length; i += 1) {
                setLine(i);
                await new Promise((resolve) => speak(lesson.lines[i].en, resolve));
              }
            }}>노래 듣기</button>
            <button type="button" onClick={() => speak(lesson.lines[line].en)}>따라 부르기</button>
          </div>
        </section>
      )}
      {lesson.kind === "tale" && (
        <section className="card scene">
          <div className="picture">{lesson.pages[page].scene}</div>
          <p className="prompt">
            {lesson.pages[page].en.split(" ").map((token, index) => {
              const key = token.replace(/[^A-Za-z]/g, "").toLowerCase();
              return <button key={index} type="button" className="word" onClick={() => { setWord({ en: key, ko: lesson.pages[page].words[key] || "" }); speak(key); }}>{token} </button>;
            })}
          </p>
          <p>{lesson.pages[page].ko}</p>
          {word && <p className="hint">{word.en}: {word.ko || "뜻을 같이 들어 보세요"}</p>}
          <div className="actions">
            <button type="button" disabled={page <= 0} onClick={() => setPage(page - 1)}>이전</button>
            <button type="button" onClick={() => speak(lesson.pages[page].en)}>읽어 주기</button>
            <button type="button" onClick={async () => {
              for (let i = 0; i < lesson.pages.length; i += 1) {
                setPage(i);
                await new Promise((resolve) => speak(lesson.pages[i].en, resolve));
              }
            }}>자동 재생</button>
            <button type="button" disabled={page >= lesson.pages.length - 1} onClick={() => setPage(page + 1)}>다음</button>
          </div>
        </section>
      )}
      {lesson.kind === "dialogue" && (
        <section className="card">
          {lesson.lines.map((item, index) => (
            <p key={index} className={item.speaker === lesson.child_role ? "me" : "other"}>{item.en}<small>{item.ko}</small></p>
          ))}
          <div className="actions">
            <button type="button" onClick={async () => { for (const item of lesson.lines) await new Promise((resolve) => speak(item.en, resolve)); }}>대화 듣기</button>
            <button type="button" onClick={record}>내 말 녹음</button>
          </div>
          {recordingUrl && <audio controls src={recordingUrl} />}
          {lesson.lines.map((item, index) => {
            if (item.speaker !== lesson.child_role) return null;
            const qid = `line-${index}`;
            const options = lesson.choices?.[item.en] || [item.en];
            return (
              <div key={qid} className="answer-box">
                <p>아이 역할: {item.ko}</p>
                {speakMode === "speech" ? (
                  <button type="button" onClick={async () => {
                    try {
                      const text = await recognizeOnce();
                      setHeard(text);
                      setAnswers({ ...answers, [qid]: text });
                    } catch {
                      setSpeakMode("choice");
                    }
                  }}>말하기</button>
                ) : (
                  options.map((option) => (
                    <button key={option} type="button" className={answers[qid] === option ? "on" : ""} onClick={() => setAnswers({ ...answers, [qid]: option })}>{option}</button>
                  ))
                )}
                {heard && <p>들은 말: {heard}</p>}
              </div>
            );
          })}
          {!canRecognize() && <p className="hint">이 기기에서는 음성인식 대신 보기를 고르면 됩니다.</p>}
        </section>
      )}
      {(lesson.quiz || []).map((item) => (
        <section key={item.id} className="card">
          <p>{item.prompt}</p>
          {item.type === "listen" && <button type="button" onClick={() => speak(item.speak)}>다시 듣기</button>}
          {item.options && item.options.map((option) => (
            <button key={option} type="button" className={answers[item.id] === option ? "on" : ""} onClick={() => setAnswers({ ...answers, [item.id]: option })}>{option}</button>
          ))}
          {item.type === "blank" && <input value={answers[item.id] || ""} onChange={(e) => setAnswers({ ...answers, [item.id]: e.target.value })} />}
          {item.type === "order" && (
            <OrderBox items={item.items} value={answers[item.id] || []} onChange={(value) => setAnswers({ ...answers, [item.id]: value })} />
          )}
        </section>
      ))}
      {assignment.status === "graded" && <p>점수 {assignment.score}/{assignment.max_score}</p>}
      {error && <p className="error">{error}</p>}
      {assignment.status !== "graded" && (
        <button className="primary" type="button" onClick={async () => {
          try {
            await post(`/api/child/english/${assignment.id}/submit`, { answers, speak_mode: speakMode, study_seconds: Math.round((Date.now() - started) / 1000) });
            onDone();
          } catch (err) { setError(err.message); }
        }}>다 했어요</button>
      )}
    </main>
  );
}

function FindPick({ sets, childrenList, onDone }) {
  const [picked, setPicked] = useState(childrenList.map((c) => c.id));
  const [error, setError] = useState("");
  return (
    <main className="wrap">
      <h1>찾아서 찍기 내기</h1>
      <p className="lead">컵, 의자, 책처럼 카메라가 알아볼 수 있는 물건만 나옵니다.</p>
      {childrenList.map((child) => (
        <label key={child.id} className="check">
          <input type="checkbox" checked={picked.includes(child.id)} onChange={() => setPicked((prev) => prev.includes(child.id) ? prev.filter((x) => x !== child.id) : [...prev, child.id])} />
          {child.name}
        </label>
      ))}
      {sets.map((item) => (
        <button key={item.id} className="row" type="button" onClick={async () => {
          try {
            await post("/api/parent/find/assign", { set_id: item.id, child_ids: picked });
            onDone();
          } catch (err) { setError(err.message); }
        }}>{item.title} · {item.words.join(", ")}</button>
      ))}
      {error && <p className="error">{error}</p>}
    </main>
  );
}

function FindReview({ hunt, onDone }) {
  const [marks, setMarks] = useState({});
  const [current, setCurrent] = useState(hunt);
  return (
    <main className="wrap">
      <button type="button" onClick={onDone}>뒤로</button>
      <h1>{current.child.name} · {current.title}</h1>
      {current.words.map((word) => (
        <article key={word.en} className="card">
          <strong>{word.en}</strong> · {word.ko} · {findStatusName(word.status)}
          {word.photo_url && <img className="preview" src={word.photo_url} alt={word.en} />}
          {word.spoken && <p>따라 말한 내용: {word.spoken}</p>}
          <div className="actions">
            <button type="button" onClick={() => setMarks({ ...marks, [word.en]: "O" })}>O</button>
            <button type="button" onClick={() => setMarks({ ...marks, [word.en]: "X" })}>X</button>
            {word.photo_url && <button type="button" onClick={async () => {
              const data = await apiDelete(`/api/parent/find/${current.id}/photo/${encodeURIComponent(word.en)}`);
              setCurrent(data.hunt);
            }}>사진 지우기</button>}
          </div>
        </article>
      ))}
      <button className="primary" type="button" onClick={async () => { await post(`/api/parent/find/${current.id}/grade`, { marks }); onDone(); }}>확인 저장</button>
    </main>
  );
}

function OrderBox({ items, value, onChange }) {
  return (
    <div>
      {items.map((item) => (
        <button key={item} type="button" onClick={() => { if (!value.includes(item)) onChange([...value, item]); }}>{item}</button>
      ))}
      <p>고른 순서: {value.join(" → ") || "아직 없음"}</p>
      <button type="button" onClick={() => onChange([])}>다시 고르기</button>
    </div>
  );
}
