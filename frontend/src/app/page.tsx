"use client";

import { useEffect, useState } from "react";
import { api, DashboardStats, gradeBadgeClass, gradeLabel } from "@/lib/api";
import { Users, AlertTriangle, CheckCircle, Brain, Upload, ArrowRight } from "lucide-react";
import Link from "next/link";

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getStats().then(setStats).catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="card p-8 text-center">
        <p className="text-red-400 mb-2">无法连接后端服务</p>
        <p className="text-gray-500 text-sm">{error}</p>
        <p className="text-gray-500 text-sm mt-2">
          请先启动后端: <code className="text-blue-400">cd backend && uvicorn app.main:app --reload</code>
        </p>
      </div>
    );
  }

  if (!stats) {
    return <div className="text-gray-500 animate-pulse">加载中...</div>;
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white">仪表盘</h1>
        <p className="text-gray-500 mt-1">PMP-Agent 病理分级智能体平台概览</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon={<Users className="w-5 h-5 text-blue-400" />}
          label="总病例数"
          value={stats.total_cases}
          sub="已录入系统"
        />
        <StatCard
          icon={<AlertTriangle className="w-5 h-5 text-red-400" />}
          label="高级别"
          value={stats.high_grade_count}
          sub={`${stats.total_cases ? Math.round((stats.high_grade_count / stats.total_cases) * 100) : 0}%`}
        />
        <StatCard
          icon={<CheckCircle className="w-5 h-5 text-green-400" />}
          label="低级别"
          value={stats.low_grade_count}
          sub={`${stats.total_cases ? Math.round((stats.low_grade_count / stats.total_cases) * 100) : 0}%`}
        />
        <StatCard
          icon={<Brain className="w-5 h-5 text-purple-400" />}
          label="预测次数"
          value={stats.predictions_count}
          sub={stats.model_trained ? `模型准确率 ${((stats.latest_accuracy || 0) * 100).toFixed(1)}%` : "模型未训练"}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-white mb-4">快速开始</h2>
          <div className="space-y-3">
            <QuickStep
              step="1"
              title="导入临床数据"
              desc="上传 CSV 文件，包含约 160 例病例（高级别/低级别各 80 例）"
              href="/cases"
            />
            <QuickStep
              step="2"
              title="上传 DICOM 影像"
              desc="为每个病例关联 DICOM 序列文件"
              href="/cases"
            />
            <QuickStep
              step="3"
              title="训练分级模型"
              desc="基于标注数据训练病理分级模型"
              href="/model"
            />
            <QuickStep
              step="4"
              title="智能体分析"
              desc="对新病例进行分级预测并生成报告"
              href="/agent"
            />
          </div>
        </div>

        <div className="card p-6">
          <h2 className="text-lg font-semibold text-white mb-4">数据分布</h2>
          <div className="space-y-4">
            <BarRow label="高级别" count={stats.high_grade_count} total={stats.total_cases} color="bg-red-500" />
            <BarRow label="低级别" count={stats.low_grade_count} total={stats.total_cases} color="bg-green-500" />
            <BarRow label="未标注" count={stats.unknown_count} total={stats.total_cases} color="bg-gray-500" />
          </div>

          <div className="mt-6 p-4 bg-gray-800/50 rounded-lg">
            <div className="flex items-center gap-2 mb-2">
              <div className={`w-2 h-2 rounded-full ${stats.model_trained ? "bg-green-400" : "bg-yellow-400"}`} />
              <span className="text-sm text-gray-300">
                模型状态: {stats.model_trained ? "已训练" : "未训练（使用规则引擎）"}
              </span>
            </div>
            {stats.latest_accuracy && (
              <p className="text-sm text-gray-500">
                最新准确率: {(stats.latest_accuracy * 100).toFixed(1)}%
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({ icon, label, value, sub }: { icon: React.ReactNode; label: string; value: number; sub: string }) {
  return (
    <div className="stat-card">
      <div className="flex items-center justify-between">
        {icon}
        <span className="text-xs text-gray-500">{sub}</span>
      </div>
      <p className="text-3xl font-bold text-white">{value}</p>
      <p className="text-sm text-gray-400">{label}</p>
    </div>
  );
}

function QuickStep({ step, title, desc, href }: { step: string; title: string; desc: string; href: string }) {
  return (
    <Link href={href} className="flex items-center gap-4 p-3 rounded-lg hover:bg-gray-800/50 transition-colors group">
      <div className="w-8 h-8 rounded-full bg-blue-600/20 text-blue-400 flex items-center justify-center text-sm font-bold">
        {step}
      </div>
      <div className="flex-1">
        <p className="text-sm font-medium text-gray-200">{title}</p>
        <p className="text-xs text-gray-500">{desc}</p>
      </div>
      <ArrowRight className="w-4 h-4 text-gray-600 group-hover:text-blue-400 transition-colors" />
    </Link>
  );
}

function BarRow({ label, count, total, color }: { label: string; count: number; total: number; color: string }) {
  const pct = total ? (count / total) * 100 : 0;
  return (
    <div>
      <div className="flex justify-between text-sm mb-1">
        <span className="text-gray-400">{label}</span>
        <span className="text-gray-300">{count} ({pct.toFixed(0)}%)</span>
      </div>
      <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
        <div className={`h-full ${color} rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
