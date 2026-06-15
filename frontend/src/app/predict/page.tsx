"use client";

import { useEffect, useState } from "react";
import { api, Case, Prediction, gradeBadgeClass, gradeLabel } from "@/lib/api";
import { Brain, Play } from "lucide-react";

export default function PredictPage() {
  const [cases, setCases] = useState<Case[]>([]);
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [selected, setSelected] = useState<string>("");
  const [result, setResult] = useState<Prediction | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.getCases().then(setCases);
    api.getPredictions().then(setPredictions);
  }, []);

  const handlePredict = async () => {
    if (!selected) return;
    setLoading(true);
    try {
      const pred = await api.predict(selected);
      setResult(pred);
      setPredictions((prev) => [pred, ...prev]);
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : "预测失败");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">分级预测</h1>
        <p className="text-gray-500 mt-1">基于 DICOM + 临床数据进行病理分级预测</p>
      </div>

      <div className="card p-6">
        <div className="flex gap-4 items-end">
          <div className="flex-1">
            <label className="text-sm text-gray-400 mb-1 block">选择病例</label>
            <select
              className="input-field"
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
            >
              <option value="">-- 选择病例 --</option>
              {cases.map((c) => (
                <option key={c.case_id} value={c.case_id}>
                  {c.case_id} ({gradeLabel(c.grade_label)})
                </option>
              ))}
            </select>
          </div>
          <button
            className="btn-primary flex items-center gap-2"
            onClick={handlePredict}
            disabled={!selected || loading}
          >
            <Play className="w-4 h-4" />
            {loading ? "预测中..." : "开始预测"}
          </button>
        </div>
      </div>

      {result && (
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <Brain className="w-5 h-5 text-purple-400" />
            预测结果 — {result.case_id}
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            <div className="bg-gray-800/50 rounded-lg p-4 text-center">
              <p className="text-sm text-gray-500 mb-1">预测分级</p>
              <span className={`text-lg ${gradeBadgeClass(result.predicted_grade)}`}>
                {gradeLabel(result.predicted_grade)}
              </span>
            </div>
            <div className="bg-gray-800/50 rounded-lg p-4 text-center">
              <p className="text-sm text-gray-500 mb-1">置信度</p>
              <p className="text-2xl font-bold text-white">{(result.confidence * 100).toFixed(1)}%</p>
            </div>
            <div className="bg-gray-800/50 rounded-lg p-4 text-center">
              <p className="text-sm text-gray-500 mb-1">模型版本</p>
              <p className="text-lg text-gray-300">{result.model_version}</p>
            </div>
          </div>

          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span className="text-red-400">高级别</span>
              <span>{(result.high_prob * 100).toFixed(1)}%</span>
            </div>
            <div className="h-3 bg-gray-800 rounded-full overflow-hidden flex">
              <div className="bg-red-500 h-full" style={{ width: `${result.high_prob * 100}%` }} />
              <div className="bg-green-500 h-full" style={{ width: `${result.low_prob * 100}%` }} />
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-green-400">低级别</span>
              <span>{(result.low_prob * 100).toFixed(1)}%</span>
            </div>
          </div>
        </div>
      )}

      <div className="card overflow-hidden">
        <div className="p-4 border-b border-gray-800">
          <h2 className="font-semibold text-white">历史预测记录</h2>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-800 text-gray-500">
              <th className="text-left p-4">病例</th>
              <th className="text-left p-4">预测</th>
              <th className="text-left p-4">置信度</th>
              <th className="text-left p-4">高级别%</th>
              <th className="text-left p-4">时间</th>
            </tr>
          </thead>
          <tbody>
            {predictions.length === 0 ? (
              <tr><td colSpan={5} className="p-8 text-center text-gray-500">暂无预测记录</td></tr>
            ) : predictions.map((p) => (
              <tr key={p.id} className="border-b border-gray-800/50">
                <td className="p-4 font-mono text-blue-400">{p.case_id}</td>
                <td className="p-4"><span className={gradeBadgeClass(p.predicted_grade)}>{gradeLabel(p.predicted_grade)}</span></td>
                <td className="p-4">{(p.confidence * 100).toFixed(1)}%</td>
                <td className="p-4">{(p.high_prob * 100).toFixed(1)}%</td>
                <td className="p-4 text-gray-500">{new Date(p.created_at).toLocaleString("zh-CN")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
