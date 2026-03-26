"use client";

import { useState, useRef } from "react";
import { datasets } from "@/lib/api";

interface DatasetUploadProps {
  datasetId: string;
  version: number;
  onUploadComplete?: (count: number) => void;
}

export function DatasetUpload({
  datasetId,
  version,
  onUploadComplete,
}: DatasetUploadProps) {
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  async function handleUpload() {
    const file = fileRef.current?.files?.[0];
    if (!file) {
      setError("Please select a file.");
      return;
    }

    const ext = file.name.split(".").pop()?.toLowerCase();
    if (ext !== "csv" && ext !== "jsonl") {
      setError("Only .csv and .jsonl files are supported.");
      return;
    }

    setUploading(true);
    setError(null);
    setSuccess(null);

    try {
      const result = await datasets.uploadFile(datasetId, version, file);
      setSuccess(`Uploaded ${result.uploaded} datapoints.`);
      onUploadComplete?.(result.uploaded);
      if (fileRef.current) fileRef.current.value = "";
    } catch (err: any) {
      setError(err.message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="rounded-lg border border-gray-200 bg-white p-6">
      <h3 className="text-lg font-semibold text-gray-900">Upload Data</h3>
      <p className="mt-1 text-sm text-gray-500">
        Upload a .csv or .jsonl file with &quot;input&quot; and
        &quot;expected_output&quot; columns.
      </p>

      <div className="mt-4 flex items-center gap-3">
        <input
          ref={fileRef}
          type="file"
          accept=".csv,.jsonl"
          className="block w-full text-sm text-gray-500 file:mr-4 file:rounded-lg file:border-0 file:bg-brand-50 file:px-4 file:py-2 file:text-sm file:font-medium file:text-brand-700 hover:file:bg-brand-100"
        />
        <button
          onClick={handleUpload}
          disabled={uploading}
          className="inline-flex items-center rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-brand-700 disabled:opacity-50"
        >
          {uploading ? "Uploading..." : "Upload"}
        </button>
      </div>

      {error && (
        <p className="mt-3 text-sm text-red-600">{error}</p>
      )}
      {success && (
        <p className="mt-3 text-sm text-green-600">{success}</p>
      )}
    </div>
  );
}
