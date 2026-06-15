"use client";

import { useEffect, useState } from "react";
import { api, Case, AgentAnalysis, gradeBadgeClass, gradeLabel } from "@/lib/api";
import { Bot, AlertTriangle, Lightbulb } from "lucide-react";

export default function AgentPage() {
  const [cases, setCases] = useState<Case[]>([]);
  const [selected, setSelected] = useState("");
  const [analysis, setAnalysis] = useState<AgentAnalysis | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.getCases().then(setCases);
  }, []);

  const handleAnalyze = async () => {
    if (!selected) return;
    setLoading(true);
    try {
      const result = await api.agentAnalyze(selected);
      setAnalysis(result);
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : "分析失败");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Bot className="w-7 h-7 text-blue-400" />
          智能体分析
        </h1>
        <p className="text-gray-500 mt-1">PMP-Agent 综合分析 DICOM 影像与临床数据，生成分级报告</p>
      </div>

      <div className="card p-6">
        <div className="flex gap-4 items-end">
          <div className="flex-1">
            <label className="text-sm text-gray-400 mb-1 block">选择病例</label>
            <select className="input-field" value={selected} onChange={(e) => setSelected(e.target.value)}>
              <option value="">-- 选择病例 --</option>
              {cases.map((c) => (
                <option key={c.case_id} value={c.case_id}>{c.case_id}</option>
              ))}
            </select>
          </div>
          <button className="btn-primary flex items-center gap-2" onClick={handleAnalyze} disabled={!selected || loading}>
            <Bot className="w-4 h-4" />
            {loading ? "分析中..." : "启动智能体"}
          </button>
        </div>
      </div>

      {analysis && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="stat-card">
              <p className="text-sm text-gray-500">预测分级</p>
              <span className={`text-xl ${gradeBadgeClass(analysis.predicted_grade)}`}>
                {gradeLabel(analysis.predicted_grade)}
              </span>
            </div>
            <div className="stat-card">
              <p className="text-sm text-gray-500">置信度</p>
              <p className="text-2xl font-bold text-white">{(analysis.confidence * 100).toFixed(1)}%</p>
            </div>
            <div className="stat-card">
              <p className="text-sm text-gray-500">病例 ID</p>
              <p className="text-xl font-mono text-blue-400">{analysis.case_id}</p>
            </div>
          </div>

          <div className="card p-6">
            <h3 className="font-semibold text-white mb-3 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-red-400" /> 风险因素
            </h3>
            <ul className="space-y-2">
              {analysis.risk_factors.map((rf, i) => (
                <li key={i} className="text-sm text-gray-300 flex items-start gap-2">
                  <span className="text-red-400 mt-0.5">•</span> {rf}
                </li>
              ))}
            </ul>
          </div>

          <div className="card p-6">
            <h3 className="font-semibold text-white mb-3 flex items-center gap-2">
              <Lightbulb className="w-4 h-4 text-yellow-400" /> 临床建议
            </h3>
            <ul className="space-y-2">
              {analysis.recommendations.map((rec, i) => (
                <li key={i} className="text-sm text-gray-300 flex items-start gap-2">
                  <span className="text-yellow-400 mt-0.5">{i + 1}.</span> {rec}
                </li>
              ))}
            </ul>
          </div>

          <div className="card p-6">
            <h3 className="font-semibold text-white mb-3">完整分析报告</h3>
            <pre className="text-sm text-gray-300 whitespace-pre-wrap font-sans leading-relaxed">
              {analysis.report}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
