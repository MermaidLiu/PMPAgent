"use client";

import { useEffect, useState } from "react";
import { api, ModelMetrics } from "@/lib/api";
import { Settings, Play, CheckCircle, XCircle } from "lucide-react";

export default function ModelPage() {
  const [status, setStatus] = useState<{ trained: boolean; version: string | null; feature_count?: number } | null>(null);
  const [metrics, setMetrics] = useState<ModelMetrics[]>([]);
  const [training, setTraining] = useState(false);
  const [latestResult, setLatestResult] = useState<ModelMetrics | null>(null);
  const [error, setError] = useState("");

  const load = () => {
    api.getModelStatus().then(setStatus);
    api.getModelMetrics().then(setMetrics);
  };

  useEffect(() => { load(); }, []);

  const handleTrain = async () => {
    setTraining(true);
    setError("");
    try {
      const result = await api.trainModel();
      setLatestResult(result);
      load();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "训练失败");
    } finally {
      setTraining(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Settings className="w-7 h-7 text-gray-400" />
          模型训练
        </h1>
        <p className="text-gray-500 mt-1">基于标注病例训练病理分级模型（Radiomics + 临床特征融合）</p>
      </div>

      <div className="card p-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            {status?.trained ? (
              <CheckCircle className="w-6 h-6 text-green-400" />
            ) : (
              <XCircle className="w-6 h-6 text-yellow-400" />
            )}
            <div>
              <p className="font-medium text-white">
                {status?.trained ? `模型已训练 (${status.version})` : "模型未训练"}
              </p>
              <p className="text-sm text-gray-500">
                {status?.trained
                  ? `${status.feature_count} 个特征`
                  : "需要至少 10 例标注数据，建议 160 例（高级别/低级别各 80）"}
              </p>
            </div>
          </div>
          <button className="btn-primary flex items-center gap-2" onClick={handleTrain} disabled={training}>
            <Play className="w-4 h-4" />
            {training ? "训练中..." : "开始训练"}
          </button>
        </div>
        {error && <p className="text-red-400 text-sm mt-4">{error}</p>}
      </div>

      {latestResult && (
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-white mb-4">最新训练结果</h2>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
            <MetricBox label="准确率" value={latestResult.accuracy} />
            <MetricBox label="精确率" value={latestResult.precision_high} />
            <MetricBox label="召回率" value={latestResult.recall_high} />
            <MetricBox label="F1" value={latestResult.f1_high} />
            <MetricBox label="AUC" value={latestResult.auc} />
          </div>
          <p className="text-sm text-gray-500 mt-4">
            训练集 {latestResult.train_samples} / 测试集 {latestResult.test_samples}
          </p>
        </div>
      )}

      <div className="card p-6">
        <h2 className="text-lg font-semibold text-white mb-4">训练说明</h2>
        <div className="text-sm text-gray-400 space-y-2">
          <p>1. 在「病例管理」中导入 clinical.csv（含 grade_label 标注）</p>
          <p>2. 为病例上传对应 DICOM 文件（可选，提升模型性能）</p>
          <p>3. 点击「开始训练」，模型将融合以下特征：</p>
          <ul className="list-disc list-inside ml-4 space-y-1 text-gray-500">
            <li>临床: 年龄、性别、CA125、CEA、腹水、肿瘤大小、Ki-67</li>
            <li>影像: DICOM 灰度统计、熵、偏度、层间变异等 Radiomics 特征</li>
          </ul>
          <p>4. 训练完成后，「分级预测」和「智能体分析」将自动使用新模型</p>
        </div>
      </div>

      {metrics.length > 0 && (
        <div className="card overflow-hidden">
          <div className="p-4 border-b border-gray-800">
            <h2 className="font-semibold text-white">训练历史</h2>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-800 text-gray-500">
                <th className="text-left p-4">时间</th>
                <th className="text-left p-4">准确率</th>
                <th className="text-left p-4">AUC</th>
                <th className="text-left p-4">F1</th>
                <th className="text-left p-4">样本</th>
              </tr>
            </thead>
            <tbody>
              {metrics.map((m) => (
                <tr key={m.id} className="border-b border-gray-800/50">
                  <td className="p-4 text-gray-500">{new Date(m.created_at).toLocaleString("zh-CN")}</td>
                  <td className="p-4">{(m.accuracy * 100).toFixed(1)}%</td>
                  <td className="p-4">{m.auc.toFixed(3)}</td>
                  <td className="p-4">{m.f1_high.toFixed(3)}</td>
                  <td className="p-4">{m.train_samples}/{m.test_samples}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function MetricBox({ label, value }: { label: string; value: number }) {
  const pct = (value * 100).toFixed(1);
  const color = value >= 0.8 ? "text-green-400" : value >= 0.6 ? "text-yellow-400" : "text-red-400";
  return (
    <div className="bg-gray-800/50 rounded-lg p-4 text-center">
      <p className="text-xs text-gray-500 mb-1">{label}</p>
      <p className={`text-2xl font-bold ${color}`}>{pct}%</p>
    </div>
  );
}
