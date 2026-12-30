import { useEffect, useMemo, useState } from "react";
import { get, post } from "./api.js";
import InkCanvas from "./InkCanvas.jsx";
import { speak } from "./speech.js";

export function ParentHabits({ home, onSettings, onDictation, onWeekly, onDictationGrade, onReward }) {
  return (
    <>
      <div className="actions">
        <button type="button" onClick={onDictation}>받아쓰기 내기</button>
        <button type="button" onClick={onSettings}>오늘 분량·보상</button>
        <button type="button" onClick={onWeekly}>주간 리포트</button>
      </div>
      {home.dictation_pending?.length > 0 && (
        <section className="card">
          <h2>채점할 받아쓰기</h2>
          {home.dictation_pending.map((item) => (
            <button key={item.id} className="row" type="button" onClick={() => onDictationGrade(item.id)}>
              {item.child.name} · {item.title}
            </button>
          ))}
        </section>
      )}
      {home.reward_pending?.length > 0 && (
        <section className="card">
          <h2>보상 요청</h2>
          {home.reward_pending.map((item) => (
            <article key={item.id}>
              <p>{item.child.name} · {item.reward_text} · 도장 {item.stamps_spent}개</p>
              <div className="actions">
                <button className="primary" type="button" onClick={() => onReward(item.id, "approve")}>승인</button>
                <button type="button" onClick={() => onReward(item.id, "reject")}>다음에</button>
              </div>
            </article>
          ))}
        </section>
      )}
    </>
  );
}

export function SettingsForm({ childrenList, onDone }) {
  const child = childrenList[0];
  const habit = child?.habit || {};
  const [childId, setChildId] = useState(child?.id || "");
  const [review, setReview] = useState(habit.review_enabled !== false);
  const [minutes, setMinutes] = useState(habit.daily_minutes || 10);
  const [count, setCount] = useState(habit.daily_count || 5);
  const [reward, setReward] = useState(habit.reward_text || "주말 게임 30분");
  const [need, setNeed] = useState(habit.reward_stamps_needed || 5);
  const [error, setError] = useState("");
  return (
    <main className="wrap">
      <h1>오늘 분량과 보상</h1>
      <label>아이
        <select value={childId} onChange={(e) => setChildId(Number(e.target.value))}>
          {childrenList.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </label>
      <label className="check"><input type="checkbox" checked={review} onChange={(e) => setReview(e.target.checked)} />틀린 문제 다시 풀기</label>
      <label>하루 공부 시간(분)<input type="number" min="5" max="20" value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} /></label>
      <label>하루 문항 수<input type="number" min="1" max="20" value={count} onChange={(e) => setCount(Number(e.target.value))} /></label>
      <label>보상<input value={reward} onChange={(e) => setReward(e.target.value)} /></label>
      <label>필요한 도장 수<input type="number" min="1" max="30" value={need} onChange={(e) => setNeed(Number(e.target.value))} /></label>
      {error && <p className="error">{error}</p>}
      <button className="primary" type="button" onClick={async () => {
        try {
          await post(`/api/parent/children/${childId}/settings`, {
            review_enabled: review,
            daily_minutes: minutes,
            daily_count: count,
            reward_text: reward,
            reward_stamps_needed: need,
          });
          onDone();
        } catch (err) { setError(err.message); }
      }}>저장</button>
    </main>
  );
}

export function DictationForm({ childrenList, onDone }) {
  const [language, setLanguage] = useState("ko");
  const [words, setWords] = useState("");
  const [picked, setPicked] = useState(childrenList.map((c) => c.id));
  const [error, setError] = useState("");
  return (
    <main className="wrap">
      <h1>받아쓰기 내기</h1>
      <p className="lead">비워 두면 학년에 맞는 기본 목록을 씁니다.</p>
      <label>언어
        <select value={language} onChange={(e) => setLanguage(e.target.value)}>
          <option value="ko">한글</option>
          <option value="en">영어</option>
        </select>
      </label>
      <label>단어 목록<textarea value={words} onChange={(e) => setWords(e.target.value)} placeholder="한 줄에 하나씩" /></label>
      {childrenList.map((child) => (
        <label key={child.id} className="check">
          <input type="checkbox" checked={picked.includes(child.id)} onChange={() => setPicked((prev) => prev.includes(child.id) ? prev.filter((x) => x !== child.id) : [...prev, child.id])} />
          {child.name}
        </label>
      ))}
      {error && <p className="error">{error}</p>}
      <button className="primary" type="button" onClick={async () => {
        try {
          await post("/api/parent/dictation/assign", { language, words, child_ids: picked, title: language === "ko" ? "한글 받아쓰기" : "영어 받아쓰기" });
          onDone();
        } catch (err) { setError(err.message); }
      }}>아이에게 내기</button>
    </main>
  );
}

export function DictationGrade({ dictation, onDone }) {
  const [marks, setMarks] = useState({});
  return (
    <main className="wrap">
      <h1>{dictation.child.name} 받아쓰기</h1>
      {dictation.items.map((item) => (
        <article key={item.id} className="card">
          <strong>{item.text}</strong>
          <InkCanvas pageKey={item.id} ink={dictation.ink || {}} onChange={() => {}} readOnly background={<div className="paper"><p>아이 글씨</p></div>} />
          <div className="actions">
            <button type="button" className={marks[item.id]?.mark === "O" ? "primary" : ""} onClick={() => setMarks({ ...marks, [item.id]: { mark: "O" } })}>O</button>
            <button type="button" className={marks[item.id]?.mark === "X" ? "primary" : ""} onClick={() => setMarks({ ...marks, [item.id]: { mark: "X" } })}>X</button>
          </div>
        </article>
      ))}
      <button className="primary" type="button" onClick={async () => { await post(`/api/parent/dictation/${dictation.id}/grade`, { marks }); onDone(); }}>채점 저장</button>
    </main>
  );
}

export function WeeklyReport({ report, onBack }) {
  return (
    <main className="wrap">
      <button type="button" onClick={onBack}>뒤로</button>
      <h1>{report.child.name} 이번 주</h1>
      <section className="card">
        <p>학습 {report.count}회</p>
        <p>정답률 {report.accuracy == null ? "-" : `${report.accuracy}%`}</p>
        <p>공부 {Math.round((report.study_seconds || 0) / 60)}분</p>
        <p>도장 {report.habit?.stamps || 0}개 · 연속 {report.habit?.streak_days || 0}일</p>
      </section>
      <section className="card">
        <h2>자주 틀린 단원</h2>
        {(report.weak_topics || []).length === 0 && <p>이번 주 오답이 없어요.</p>}
        {(report.weak_topics || []).map((item) => <p key={item.topic}>{item.topic} · {item.count}번</p>)}
      </section>
    </main>
  );
}

export function ChildToday({ today, dictations, onOpen, onReview, onDictation, onTrace, onChallenge, onDiagnostic, onComplete, onReward }) {
  const habit = today.habit || {};
  return (
    <section className="card today-card">
      <h2>오늘의 학습</h2>
      <p>{today.minutes}분 · {today.count}개 · 도장 {habit.stamps || 0}개 · 연속 {habit.streak_days || 0}일</p>
      {today.done ? <p className="lead">오늘 학습을 마쳤어요. 도장을 받았어요.</p> : null}
      {(today.items || []).map((item) => (
        <button key={`${item.kind}-${item.id}`} className="row" type="button" onClick={() => {
          if (item.kind === "review") onReview(item.id);
          else if (item.kind === "dictation") onDictation(item.id);
          else onOpen(item.id);
        }}>{item.title}</button>
      ))}
      {!today.done && (today.items || []).length === 0 && (
        <button className="primary" type="button" onClick={onComplete}>오늘 학습 완료</button>
      )}
      <div className="actions">
        <button type="button" onClick={onTrace}>따라 쓰기</button>
        <button type="button" onClick={onChallenge}>연산 도전</button>
        {!habit.diagnostic_done && <button type="button" onClick={onDiagnostic}>시작 수준 알아보기</button>}
        <button type="button" onClick={onReward}>도장 교환</button>
      </div>
      {habit.recommended_unit && <p>추천 단원: {habit.recommended_unit}</p>}
    </section>
  );
}

export function ReviewSolve({ review, onDone }) {
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  return (
    <main className="wrap">
      <h1>다시 풀기</h1>
      <p className="prompt">{review.prompt}</p>
      {(review.options || []).length > 0 ? (
        <div className="choices">
          {review.options.map((option) => (
            <button key={option} type="button" className={answer === option ? "on" : ""} onClick={() => setAnswer(option)}>{option}</button>
          ))}
        </div>
      ) : (
        <label>답<input value={answer} onChange={(e) => setAnswer(e.target.value)} /></label>
      )}
      {result && <p>{result.correct ? "맞았어요!" : `다시 연습해요. 정답은 ${result.review.answer}`}</p>}
      <button className="primary" type="button" onClick={async () => {
        const data = await post(`/api/child/reviews/${review.id}/answer`, { answer });
        setResult(data);
      }}>확인</button>
      <button type="button" onClick={onDone}>목록</button>
    </main>
  );
}

export function DictationPlay({ dictation, onDone }) {
  const [index, setIndex] = useState(0);
  const [ink, setInk] = useState(dictation.ink || {});
  const item = dictation.items[index];
  const lang = dictation.language === "en" ? "en-US" : "ko-KR";
  if (!item) return null;
  return (
    <main className="solve">
      <h1>{dictation.title}</h1>
      <p>{index + 1} / {dictation.items.length}</p>
      <div className="actions">
        <button className="primary" type="button" onClick={() => speak(item.text, null, { lang })}>듣기</button>
        <button type="button" onClick={() => speak(item.text, null, { lang })}>다시 듣기</button>
        <button type="button" onClick={() => speak(item.text, null, { lang, rate: 0.6 })}>천천히</button>
      </div>
      <InkCanvas pageKey={item.id} ink={ink} onChange={setInk} background={<div className="paper"><p>들은 말을 써 보세요.</p></div>} />
      <div className="solve-nav">
        <button type="button" disabled={index <= 0} onClick={() => setIndex(index - 1)}>이전</button>
        <button type="button" disabled={index >= dictation.items.length - 1} onClick={() => setIndex(index + 1)}>다음</button>
        <button className="primary" type="button" onClick={async () => { await post(`/api/child/dictation/${dictation.id}/submit`, { ink }); onDone(); }}>제출하기</button>
      </div>
    </main>
  );
}

export function TracePad({ onDone }) {
  const letters = ["가", "나", "다", "A", "B", "C"];
  const [index, setIndex] = useState(0);
  const [ink, setInk] = useState({});
  return (
    <main className="solve">
      <h1>따라 쓰기</h1>
      <InkCanvas pageKey={String(index)} ink={ink} onChange={setInk} background={<div className="trace-letter">{letters[index]}</div>} />
      <div className="solve-nav">
        <button type="button" onClick={onDone}>목록</button>
        <button type="button" disabled={index >= letters.length - 1} onClick={() => setIndex(index + 1)}>다음 글자</button>
      </div>
    </main>
  );
}

export function MathChallenge({ habit, onDone }) {
  const [kind, setKind] = useState("add");
  const [left, setLeft] = useState(60);
  const [score, setScore] = useState(0);
  const [answer, setAnswer] = useState("");
  const [running, setRunning] = useState(false);
  const problem = useMemo(() => makeProblem(kind), [kind, score, running]);

  useEffect(() => {
    if (!running) return undefined;
    if (left <= 0) {
      setRunning(false);
      post("/api/child/challenge", { kind, score }).catch(() => {});
      return undefined;
    }
    const timer = setTimeout(() => setLeft((value) => value - 1), 1000);
    return () => clearTimeout(timer);
  }, [running, left, kind, score]);

  return (
    <main className="wrap">
      <h1>연산 시간 도전</h1>
      <p>최고 기록 · 덧뺄셈 {habit?.best_add_score || 0} · 구구단 {habit?.best_mul_score || 0}</p>
      <div className="actions">
        <button type="button" className={kind === "add" ? "primary" : ""} onClick={() => setKind("add")}>덧셈·뺄셈</button>
        <button type="button" className={kind === "mul" ? "primary" : ""} onClick={() => setKind("mul")}>구구단</button>
      </div>
      {!running ? (
        <button className="primary" type="button" onClick={() => { setScore(0); setLeft(60); setRunning(true); }}>1분 시작</button>
      ) : (
        <>
          <p>남은 시간 {left}초 · 맞힌 수 {score}</p>
          <p className="prompt">{problem.prompt}</p>
          <label>답<input value={answer} onChange={(e) => setAnswer(e.target.value)} inputMode="numeric" /></label>
          <button className="primary" type="button" onClick={() => {
            if (String(answer).trim() === String(problem.answer)) setScore((value) => value + 1);
            setAnswer("");
          }}>확인</button>
        </>
      )}
      <button type="button" onClick={onDone}>목록</button>
    </main>
  );
}

function makeProblem(kind) {
  if (kind === "mul") {
    const a = 2 + Math.floor(Math.random() * 8);
    const b = 1 + Math.floor(Math.random() * 9);
    return { prompt: `${a} × ${b} = ?`, answer: a * b };
  }
  const a = 1 + Math.floor(Math.random() * 20);
  const b = 1 + Math.floor(Math.random() * 20);
  if (Math.random() > 0.5) return { prompt: `${a} + ${b} = ?`, answer: a + b };
  const big = Math.max(a, b);
  const small = Math.min(a, b);
  return { prompt: `${big} - ${small} = ?`, answer: big - small };
}

export function Diagnostic({ questions, onDone }) {
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  return (
    <main className="wrap">
      <h1>시작 수준 알아보기</h1>
      {questions.map((item) => (
        <label key={item.id}>{item.prompt}<input value={answers[item.id] || ""} onChange={(e) => setAnswers({ ...answers, [item.id]: e.target.value })} /></label>
      ))}
      {result && <p>{result.score}/{result.total} · 추천 단원 {result.recommended_unit}</p>}
      <button className="primary" type="button" onClick={async () => setResult(await post("/api/child/diagnostic", { answers }))}>결과 보기</button>
      <button type="button" onClick={onDone}>목록</button>
    </main>
  );
}

export async function loadTodayBundle() {
  const [today, dictation] = await Promise.all([get("/api/child/today"), get("/api/child/dictation")]);
  return { today: today.today, dictations: dictation.dictations };
}
