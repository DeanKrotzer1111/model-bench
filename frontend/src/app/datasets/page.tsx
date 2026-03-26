"use client";

import { useEffect, useState } from "react";
import { datasets as dsApi } from "@/lib/api";
import type { Dataset } from "@/lib/types";
import { DatasetUpload } from "@/components/DatasetUpload";

export default function DatasetsPage() {
  const [allDatasets, setAllDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [creating, setCreating] = useState(false);
  const [selectedDataset, setSelectedDataset] = useState<Dataset | null>(null);

  async function load() {
    try {
      const ds = await dsApi.list();
      setAllDatasets(ds);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!newName.trim()) return;
    setCreating(true);
    try {
      await dsApi.create({ name: newName, description: newDesc || undefined });
      setNewName("");
      setNewDesc("");
      setShowCreate(false);
      await load();
    } catch (err: any) {
      alert(err.message);
    } finally {
      setCreating(false);
    }
  }

  async function handleDelete(id: string) {
    if (!confirm("Delete this dataset and all its data?")) return;
    try {
      await dsApi.delete(id);
      setSelectedDataset(null);
      await load();
    } catch (err: any) {
      alert(err.message);
    }
  }

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-brand-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Datasets</h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage your evaluation datasets and versions.
          </p>
        </div>
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="inline-flex items-center rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-brand-700"
        >
          {showCreate ? "Cancel" : "New Dataset"}
        </button>
      </div>

      {/* Create form */}
      {showCreate && (
        <form
          onSubmit={handleCreate}
          className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Name
              </label>
              <input
                type="text"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                placeholder="My Evaluation Dataset"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Description
              </label>
              <textarea
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                rows={2}
                className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                placeholder="Optional description..."
              />
            </div>
            <button
              type="submit"
              disabled={creating}
              className="inline-flex items-center rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-brand-700 disabled:opacity-50"
            >
              {creating ? "Creating..." : "Create Dataset"}
            </button>
          </div>
        </form>
      )}

      {/* Dataset list */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {allDatasets.map((ds) => (
          <div
            key={ds.id}
            className={`cursor-pointer rounded-lg border bg-white p-5 shadow-sm transition-all hover:shadow-md ${
              selectedDataset?.id === ds.id
                ? "border-brand-500 ring-2 ring-brand-200"
                : "border-gray-200"
            }`}
            onClick={() =>
              setSelectedDataset(selectedDataset?.id === ds.id ? null : ds)
            }
          >
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-semibold text-gray-900">{ds.name}</h3>
                <p className="mt-1 text-sm text-gray-500">
                  {ds.description || "No description"}
                </p>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleDelete(ds.id);
                }}
                className="text-gray-400 hover:text-red-500"
                title="Delete dataset"
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            </div>
            <div className="mt-3 flex items-center gap-3 text-xs text-gray-400">
              <span>{ds.version_count} version(s)</span>
              <span>{new Date(ds.created_at).toLocaleDateString()}</span>
            </div>
          </div>
        ))}
        {allDatasets.length === 0 && (
          <div className="col-span-full py-12 text-center text-gray-500">
            No datasets yet. Create one to get started.
          </div>
        )}
      </div>

      {/* Upload section for selected dataset */}
      {selectedDataset && (
        <DatasetUpload
          datasetId={selectedDataset.id}
          version={selectedDataset.version_count}
          onUploadComplete={() => load()}
        />
      )}
    </div>
  );
}
