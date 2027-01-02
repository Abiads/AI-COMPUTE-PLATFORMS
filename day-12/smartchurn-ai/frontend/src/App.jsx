import React, { useEffect, useState } from "react";

export default function App() {
  const [sourceType, setSourceType] = useState("upload");
  const [file, setFile] = useState(null);
  const [datasetUrl, setDatasetUrl] = useState("s3a://smartchurn-data/customers_large.csv");
  const [targetColumn, setTargetColumn] = useState("churned");
  const [algorithm, setAlgorithm] = useState("random_forest");
  const [testSplit, setTestSplit] = useState(0.2);

  const [jobStatus, setJobStatus] = useState(null);
  const [logs, setLogs] = useState([]);
  const [models, setModels] = useState([]);
  const [predForm, setPredForm] = useState({
    tenure_months: 14,
    monthly_charges: 79.5,
    total_charges: 1113.0,
    support_tickets: 3,
    contract_type: "Month-to-month",
    payment_method: "Electronic check",
  });
  const [prediction, setPrediction] = useState(null);

  const refreshModels = () => {
    fetch("/api/models")
      .then((r) => r.json())
      .then((d) => setModels(d.models || []))
      .catch(() => {});
  };

  useEffect(() => {
    refreshModels();
  }, []);

  const startTraining = async () => {
    setLogs([]);
    let resp;
    if (sourceType === "upload") {
      if (!file) return alert("Select a CSV file under 50 MB");
      if (file.size > 50 * 1024 * 1024) return alert("File > 50 MB; switch to S3/HTTP URL");
      const form = new FormData();
      form.append("file", file);
      resp = await fetch(
        `/api/train/upload?target_column=${targetColumn}&algorithm=${algorithm}&test_split=${testSplit}`,
        { method: "POST", body: form }
      );
    } else {
      resp = await fetch("/api/train/url", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset_url: datasetUrl, target_column: targetColumn, algorithm, test_split: testSplit }),
      });
    }
    const data = await resp.json();
    setJobStatus({ job_id: data.job_id, status: "QUEUED", progress: 0 });
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${window.location.host}/ws/jobs/${data.job_id}`);
    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data);
      setJobStatus(msg);
      setLogs((prev) => [...prev, `[${msg.status} ${msg.progress}%] ${msg.message}`]);
      if (msg.status === "COMPLETED") refreshModels();
    };
  };

  const runPrediction = async () => {
    const resp = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(predForm),
    });
    setPrediction(await resp.json());
  };

  return (
    <div style={{ fontFamily: "Segoe UI, sans-serif", maxWidth: 960, margin: "24px auto", padding: 16 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16, flexWrap: "wrap", marginBottom: 16 }}>
        <h1 style={{ margin: 0 }}>SmartChurn AI — Distributed ML Platform</h1>
        <div style={{ display: "flex", alignItems: "center", gap: 12, border: "1px solid #cbd5e1", borderRadius: 10, padding: "8px 14px", background: "#f8fafc" }}>
          <img
            src="/mentor.jpg"
            alt="Project Mentor"
            style={{ width: 56, height: 56, borderRadius: "50%", objectFit: "cover", border: "2px solid #94a3b8" }}
          />
          <div>
            <div style={{ fontSize: 12, color: "#64748b", fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.5 }}>Mentor</div>
            <div style={{ fontSize: 15, fontWeight: 700, color: "#0f172a" }}>Project Mentor</div>
          </div>
        </div>
      </div>

      <section style={{ border: "1px solid #cbd5e1", borderRadius: 8, padding: 16, marginBottom: 16 }}>
        <h2>1. Dataset &amp; Training Configuration</h2>
        <label>
          <input type="radio" checked={sourceType === "upload"} onChange={() => setSourceType("upload")} /> Upload CSV (&lt; 50 MB)
        </label>{" "}
        <label>
          <input type="radio" checked={sourceType === "url"} onChange={() => setSourceType("url")} /> S3 / HTTP URL
        </label>
        <div style={{ marginTop: 10 }}>
          {sourceType === "upload" ? (
            <input type="file" accept=".csv" onChange={(e) => setFile(e.target.files[0])} />
          ) : (
            <input style={{ width: "100%" }} value={datasetUrl} onChange={(e) => setDatasetUrl(e.target.value)} />
          )}
        </div>
        <div style={{ display: "flex", gap: 12, marginTop: 10 }}>
          <input value={targetColumn} onChange={(e) => setTargetColumn(e.target.value)} placeholder="Target column" />
          <select value={algorithm} onChange={(e) => setAlgorithm(e.target.value)}>
            <option value="random_forest">Random Forest (MLlib)</option>
            <option value="logistic_regression">Logistic Regression (MLlib)</option>
          </select>
          <input type="number" step="0.05" min="0.1" max="0.5" value={testSplit} onChange={(e) => setTestSplit(Number(e.target.value))} />
          <button onClick={startTraining}>Start Training</button>
        </div>
      </section>

      <section style={{ border: "1px solid #cbd5e1", borderRadius: 8, padding: 16, marginBottom: 16 }}>
        <h2>2. Live Training Monitor</h2>
        {jobStatus ? (
          <div>
            <p><strong>Job:</strong> {jobStatus.job_id} | <strong>Status:</strong> {jobStatus.status} ({jobStatus.progress}%)</p>
            <progress value={jobStatus.progress} max="100" style={{ width: "100%" }} />
            <pre style={{ background: "#f8fafc", padding: 10 }}>{logs.join("\n")}</pre>
          </div>
        ) : (
          <p>No active training job yet.</p>
        )}
      </section>

      <section style={{ border: "1px solid #cbd5e1", borderRadius: 8, padding: 16 }}>
        <h2>3. Prediction Tester &amp; Model Registry ({models.length} saved)</h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 8 }}>
          <input type="number" value={predForm.tenure_months} onChange={(e) => setPredForm({ ...predForm, tenure_months: Number(e.target.value) })} placeholder="Tenure" />
          <input type="number" value={predForm.monthly_charges} onChange={(e) => setPredForm({ ...predForm, monthly_charges: Number(e.target.value) })} placeholder="Monthly ($)" />
          <input type="number" value={predForm.support_tickets} onChange={(e) => setPredForm({ ...predForm, support_tickets: Number(e.target.value) })} placeholder="Tickets" />
          <select value={predForm.contract_type} onChange={(e) => setPredForm({ ...predForm, contract_type: e.target.value })}>
            <option>Month-to-month</option>
            <option>One year</option>
            <option>Two year</option>
          </select>
          <select value={predForm.payment_method} onChange={(e) => setPredForm({ ...predForm, payment_method: e.target.value })}>
            <option>Electronic check</option>
            <option>Bank transfer</option>
            <option>Credit card</option>
            <option>Mailed check</option>
          </select>
          <button onClick={runPrediction}>Predict Churn</button>
        </div>
        {prediction && (
          <p style={{ marginTop: 10, fontWeight: 700 }}>
            Prediction: {prediction.prediction === 1 ? "HIGH CHURN RISK" : "LOW CHURN RISK"} (Probability: {(prediction.probability * 100).toFixed(1)}%)
          </p>
        )}
      </section>
    </div>
  );
}
