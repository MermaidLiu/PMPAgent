"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FolderOpen,
  Brain,
  Bot,
  Settings,
  Activity,
} from "lucide-react";
import clsx from "clsx";

const nav = [
  { href: "/", label: "仪表盘", icon: LayoutDashboard },
  { href: "/cases", label: "病例管理", icon: FolderOpen },
  { href: "/predict", label: "分级预测", icon: Brain },
  { href: "/agent", label: "智能体分析", icon: Bot },
  { href: "/model", label: "模型训练", icon: Settings },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-64 min-h-screen border-r border-gray-800 bg-gray-950/80 flex flex-col">
      <div className="p-6 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center">
            <Activity className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-white">PMP-Agent</h1>
            <p className="text-xs text-gray-500">病理分级智能体</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-4 space-y-1">
        {nav.map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className={clsx(
              "flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-colors",
              pathname === href
                ? "bg-blue-600/20 text-blue-400"
                : "text-gray-400 hover:text-gray-200 hover:bg-gray-800/50"
            )}
          >
            <Icon className="w-4 h-4" />
            {label}
          </Link>
        ))}
      </nav>

      <div className="p-4 border-t border-gray-800">
        <p className="text-xs text-gray-600 text-center">v0.1.0 · DICOM + 临床融合</p>
      </div>
    </aside>
  );
}
