import { useEffect, useRef, useState } from "react";
import * as cocoSsd from "@tensorflow-models/coco-ssd";
import "@tensorflow/tfjs";
import { postForm } from "./api.js";
import { canRecognize, recognizeOnce, speak } from "./speech.js";

let modelPromise = null;
function loadModel() {
  if (!modelPromise) modelPromise = cocoSsd.load({ base: "lite_mobilenet_v2" });
  return modelPromise;
}

export async function detectObjects(image) {
  const model = await loadModel();
  return model.detect(image);
}

function beep(ok) {
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.frequency.value = ok ? 880 : 220;
  gain.gain.value = 0.05;
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start();
  osc.stop(ctx.currentTime + 0.18);
}

export default function FindSnap({ hunt, onDone }) {
  const videoRef = useRef(null);
  const [index, setIndex] = useState(0);
  const [status, setStatus] = useState("단어를 듣고 물건을 찾아 찍어요.");
  const [preview, setPreview] = useState("");
  const [stars, setStars] = useState(hunt.stars || 0);
  const [busy, setBusy] = useState(false);
  const [cameraOn, setCameraOn] = useState(false);
  const word = hunt.words[index];
  const expected = (word?.labels && word.labels.length ? word.labels : [word?.en]).filter(Boolean);

  useEffect(() => {
    let stream;
    async function openCamera() {
      if (!navigator.mediaDevices?.getUserMedia) {
        setStatus("이 브라우저는 카메라를 열 수 없어요. 사진을 골라 주세요.");
        return;
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: "environment" } },
          audio: false,
        });
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
          setCameraOn(true);
        }
      } catch {
        setStatus("카메라 권한이 필요해요. HTTPS 또는 localhost에서 허용해 주세요. 사진을 골라도 됩니다.");
      }
    }
    openCamera();
    loadModel().catch(() => setStatus("물건 알아보기를 준비하지 못했어요. 다시 시도해 주세요."));
    return () => stream && stream.getTracks().forEach((track) => track.stop());
  }, []);

  useEffect(() => {
    if (word) speak(`Find a ${word.en}!`);
  }, [word]);

  async function checkImage(image, blob) {
    setBusy(true);
    try {
      const predictions = await detectObjects(image);
      const labels = predictions.filter((item) => item.score >= 0.45).map((item) => item.class);
      const matched = labels.some((label) => expected.includes(label));
      let spoken = "";
      if (matched && canRecognize()) {
        try {
          spoken = await Promise.race([
            recognizeOnce(),
            new Promise((resolve) => setTimeout(() => resolve(""), 3500)),
          ]);
        } catch { spoken = ""; }
      }
      const form = new FormData();
      form.append("word", word.en);
      form.append("matched", matched ? "1" : "0");
      form.append("needs_parent", matched ? "0" : "1");
      form.append("labels", labels.join(","));
      form.append("spoken", spoken);
      if (blob) form.append("file", blob, "find.jpg");
      const data = await postForm(`/api/child/find/${hunt.id}/result`, form);
      setStars(data.hunt.stars);
      if (matched) {
        beep(true);
        setStatus(`잘했어요! ${word.en} 을 찾았어요. ★`);
        speak(`Great! You found a ${word.en}!`);
      } else {
        beep(false);
        setStatus("잘 모르겠어요. 다시 찍거나 부모님 확인을 기다려 주세요.");
      }
    } catch (err) {
      setStatus(err.message || "확인하지 못했어요. 다시 찍어 주세요.");
    } finally {
      setBusy(false);
    }
  }

  async function capture() {
    const video = videoRef.current;
    if (!video || !video.videoWidth) {
      setStatus("카메라가 아직 준비되지 않았어요.");
      return;
    }
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    setPreview(canvas.toDataURL("image/jpeg"));
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.86));
    await checkImage(canvas, blob);
  }

  async function fromFile(file) {
    const url = URL.createObjectURL(file);
    const image = new Image();
    image.src = url;
    await image.decode();
    setPreview(url);
    await checkImage(image, file);
  }

  if (!word) return null;

  return (
    <main className="wrap find">
      <button type="button" onClick={onDone}>목록</button>
      <h1>찾아서 찍기</h1>
      <p className="lead">사진은 기기 안에서만 알아보고, 부모님 확인용으로만 저장돼요.</p>
      <section className="card">
        <p className="eyebrow">{index + 1} / {hunt.words.length}</p>
        <h2>Find a {word.en}!</h2>
        <p>{word.ko}</p>
        <p>별 {stars}개</p>
        <button type="button" onClick={() => speak(`Find a ${word.en}!`)}>다시 듣기</button>
      </section>
      <video ref={videoRef} className={cameraOn ? "camera" : "camera hidden"} playsInline muted autoPlay />
      {preview && <img className="preview" src={preview} alt="찍은 사진" />}
      <p>{status}</p>
      <div className="actions">
        <button className="primary" type="button" disabled={busy} onClick={capture}>찍기</button>
        <label className="file-btn">사진 고르기<input type="file" accept="image/*" capture="environment" onChange={(e) => e.target.files[0] && fromFile(e.target.files[0])} /></label>
        <button type="button" onClick={() => setStatus("다시 찍어 주세요.")}>다시 찍기</button>
        <button type="button" disabled={index >= hunt.words.length - 1} onClick={() => setIndex(index + 1)}>다음 단어</button>
      </div>
    </main>
  );
}
