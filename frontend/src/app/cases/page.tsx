"use client";

import { useEffect, useState, useRef } from "react";
import { api, Case, gradeBadgeClass, gradeLabel } from "@/lib/api";
import { Upload, Plus, Trash2, FileSpreadsheet, FolderUp } from "lucide-react";

export default function CasesPage() {
  const [cases, setCases] = useState<Case[]>([]);
  const [filter, setFilter] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const csvRef = useRef<HTMLInputElement>(null);
  const dicomRef = useRef<HTMLInputElement>(null);
  const [dicomTarget, setDicomTarget] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    api.getCases(filter || undefined)
      .then(setCases)
      .catch((e) => setMessage(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, [filter]);

  const handleImportCSV = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const result = await api.importCSV(file);
      setMessage(`导入成功: ${result.imported} 新增, ${result.updated} 更新`);
      load();
    } catch (err: unknown) {
      setMessage(err instanceof Error ? err.message : "导入失败");
    }
    e.target.value = "";
  };

  const handleUploadDicom = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!dicomTarget || !e.target.files?.length) return;
    try {
      const result = await api.uploadDicom(dicomTarget, e.target.files);
      setMessage(`${dicomTarget}: 上传 ${result.uploaded_files} 个 DICOM 文件`);
      load();
    } catch (err: unknown) {
      setMessage(err instanceof Error ? err.message : "上传失败");
    }
    setDicomTarget(null);
    e.target.value = "";
  };

  const handleDelete = async (caseId: string) => {
    if (!confirm(`确认删除病例 ${caseId}?`)) return;
    await api.deleteCase(caseId);
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">病例管理</h1>
          <p className="text-gray-500 mt-1">管理 DICOM 影像与临床数据</p>
        </div>
        <div className="flex gap-2">
          <button className="btn-secondary flex items-center gap-2" onClick={() => csvRef.current?.click()}>
            <FileSpreadsheet className="w-4 h-4" /> 导入 CSV
          </button>
          <input ref={csvRef} type="file" accept=".csv" className="hidden" onChange={handleImportCSV} />
        </div>
      </div>

      {message && (
        <div className="card p-4 text-sm text-blue-300">{message}</div>
      )}

      <div className="flex gap-2">
        {["", "high", "low", "unknown"].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-3 py-1.5 rounded-lg text-sm ${
              filter === f ? "bg-blue-600 text-white" : "bg-gray-800 text-gray-400 hover:text-white"
            }`}
          >
            {f === "" ? "全部" : gradeLabel(f)}
          </button>
        ))}
      </div>

      <input ref={dicomRef} type="file" multiple className="hidden" onChange={handleUploadDicom} />

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gray-800 text-gray-500">
              <th className="text-left p-4">病例 ID</th>
              <th className="text-left p-4">年龄/性别</th>
              <th className="text-left p-4">分级</th>
              <th className="text-left p-4">CA125</th>
              <th className="text-left p-4">Ki-67</th>
              <th className="text-left p-4">肿瘤(cm)</th>
              <th className="text-left p-4">DICOM</th>
              <th className="text-left p-4">操作</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={8} className="p-8 text-center text-gray-500">加载中...</td></tr>
            ) : cases.length === 0 ? (
              <tr><td colSpan={8} className="p-8 text-center text-gray-500">
                暂无病例，请导入 CSV 临床数据
              </td></tr>
            ) : cases.map((c) => (
              <tr key={c.case_id} className="border-b border-gray-800/50 hover:bg-gray-800/30">
                <td className="p-4 font-mono text-blue-400">{c.case_id}</td>
                <td className="p-4 text-gray-300">{c.age ?? "-"} / {c.gender ?? "-"}</td>
                <td className="p-4"><span className={gradeBadgeClass(c.grade_label)}>{gradeLabel(c.grade_label)}</span></td>
                <td className="p-4 text-gray-300">{c.ca125?.toFixed(1) ?? "-"}</td>
                <td className="p-4 text-gray-300">{c.ki67?.toFixed(1) ?? "-"}</td>
                <td className="p-4 text-gray-300">{c.tumor_size?.toFixed(1) ?? "-"}</td>
                <td className="p-4">
                  {c.dicom_count > 0 ? (
                    <span className="text-green-400">{c.dicom_count} 文件</span>
                  ) : (
                    <button
                      className="text-gray-500 hover:text-blue-400 flex items-center gap-1"
                      onClick={() => { setDicomTarget(c.case_id); dicomRef.current?.click(); }}
                    >
                      <FolderUp className="w-3 h-3" /> 上传
                    </button>
                  )}
                </td>
                <td className="p-4">
                  <button onClick={() => handleDelete(c.case_id)} className="text-gray-500 hover:text-red-400">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
