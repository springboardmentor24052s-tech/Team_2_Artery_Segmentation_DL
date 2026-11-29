import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  FolderPlus,
  UploadCloud,
  Layers,
  Clock,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  Eye,
  FileImage,
  Sparkles,
  ScanLine,
  GitBranch,
  Activity,
  BrainCircuit,
  Microscope,
  ChartColumn,
  ShieldAlert,
  CircleDot,
  Target,
} from 'lucide-react';

import Button from '../components/Button';
import StatusBadge from '../components/StatusBadge';
import EmptyState from '../components/EmptyState';
import LoadingState from '../components/LoadingState';

import { useCases } from '../context/CaseContext';
import { useAuth } from '../context/AuthContext';
import { dashboardService } from '../services/dashboardService';
import { formatDateShort } from '../utils/formatters';
import { PROJECT_TITLE, DATASET_NAME } from '../utils/constants';

// ============================================================
// REUSABLE METRIC CARD
// ============================================================

function MetricCard({
  title,
  value,
  description,
  icon: Icon,
  color = 'bg-blue-50 text-blue-600 border-blue-100',
  valueColor = 'text-slate-900',
}) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-2xs flex items-center justify-between gap-3">
      <div className="min-w-0">
        <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">
          {title}
        </p>

        <p className={`text-2xl font-bold mt-1 ${valueColor}`}>
          {value}
        </p>

        <p className="text-[11px] text-slate-400 mt-0.5">
          {description}
        </p>
      </div>

      <div className={`w-10 h-10 rounded-lg flex items-center justify-center border shrink-0 ${color}`}>
        <Icon className="w-5 h-5" />
      </div>
    </div>
  );
}

// ============================================================
// MODEL USAGE BAR
// ============================================================

function ModelUsageBar({ label, count, total, color }) {
  const percentage = total > 0
    ? (count / total) * 100
    : 0;

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-3">
        <span className="text-sm font-medium text-slate-700">
          {label}
        </span>

        <span className="text-sm font-semibold text-slate-900 tabular-nums">
          {count}
          <span className="text-xs font-normal text-slate-400 ml-1">
            ({percentage.toFixed(0)}%)
          </span>
        </span>
      </div>

      <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}

// ============================================================
// CASE STATUS DISTRIBUTION
// ============================================================

function StatusDistribution({ label, count, total, color }) {
  const percentage = total > 0
    ? (count / total) * 100
    : 0;

  return (
    <div className="space-y-1.5">
      <div className="flex justify-between items-center text-xs">
        <span className="text-slate-600 font-medium">{label}</span>

        <span className="text-slate-900 font-semibold tabular-nums">
          {count}
        </span>
      </div>

      <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full ${color}`}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}

function AnalysisActivityChart({ series }) {
  const maximum = Math.max(
    1,
    ...series.map(
      (day) => day.completed + day.processing + day.failed
    )
  );
  const hasActivity = series.some(
    (day) => day.completed + day.processing + day.failed > 0
  );

  if (!hasActivity) {
    return (
      <p className="py-8 text-center text-sm text-slate-500">
        No analyses were recorded in the last seven days.
      </p>
    );
  }

  return (
    <div>
      <p className="mb-2 text-xs text-slate-500">Analyses per UTC day</p>
      <div
        role="img"
        aria-label="Seven-day analysis activity, grouped by saved analysis status"
        className="flex h-40 items-end justify-around gap-2 border-b border-l border-slate-200 px-2"
      >
        {series.map((day) => {
          const total = day.completed + day.processing + day.failed;
          const height = (value) => `${(value / maximum) * 100}%`;
          return (
            <div
              key={day.date}
              title={`${day.date} UTC: ${day.completed} completed, ${day.processing} processing, ${day.failed} failed`}
              className="flex h-full min-w-0 flex-1 flex-col items-center justify-end"
            >
              <span className="mb-1 text-[10px] tabular-nums text-slate-500">
                {total}
              </span>
              <div className="flex w-full max-w-8 flex-1 flex-col justify-end overflow-hidden rounded-t">
                <div
                  className="w-full bg-rose-500"
                  style={{ height: height(day.failed) }}
                />
                <div
                  className="w-full bg-violet-500"
                  style={{ height: height(day.processing) }}
                />
                <div
                  className="w-full bg-emerald-500"
                  style={{ height: height(day.completed) }}
                />
              </div>
              <span className="mt-1 text-[10px] text-slate-500">
                {day.date.slice(5)}
              </span>
            </div>
          );
        })}
      </div>
      <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-600">
        <span><i className="mr-1 inline-block h-2.5 w-2.5 rounded-sm bg-emerald-500" />Completed</span>
        <span><i className="mr-1 inline-block h-2.5 w-2.5 rounded-sm bg-violet-500" />Processing</span>
        <span><i className="mr-1 inline-block h-2.5 w-2.5 rounded-sm bg-rose-500" />Failed</span>
      </div>
    </div>
  );
}

// ============================================================
// MAIN DASHBOARD
// ============================================================

export default function Dashboard() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { cases, isLoading: casesLoading, error, fetchCases } = useCases();
  const [summary, setSummary] = useState(null);
  const [summaryLoading, setSummaryLoading] = useState(true);
  const [summaryError, setSummaryError] = useState(null);

  const fetchSummary = useCallback(async () => {
    setSummaryLoading(true);
    setSummaryError(null);
    try {
      setSummary(await dashboardService.getSummary());
    } catch (requestError) {
      setSummaryError(
        requestError.message || 'Failed to load dashboard statistics.'
      );
    } finally {
      setSummaryLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    dashboardService
      .getSummary()
      .then((data) => {
        if (active) {
          setSummary(data);
          setSummaryError(null);
        }
      })
      .catch((requestError) => {
        if (active) {
          setSummaryError(
            requestError.message || 'Failed to load dashboard statistics.'
          );
        }
      })
      .finally(() => {
        if (active) setSummaryLoading(false);
      });

    window.addEventListener('arteryai:refresh-dashboard', fetchSummary);
    return () => {
      active = false;
      window.removeEventListener('arteryai:refresh-dashboard', fetchSummary);
    };
  }, [fetchSummary]);

  const analytics = useMemo(() => {
    const data = summary || {};
    const workflow = data.workflow_distribution || {};
    const candidateSummary = data.candidate_summary || {};
    return {
      total: data.total_cases || 0,
      totalScans: data.total_scans || 0,
      totalAnalyses: data.total_analyses || 0,
      segmentationCount: data.segmented_analyses || 0,
      geometryCount: data.geometry_analyses || 0,
      syntaxCount: workflow.syntax || 0,
      stenosisCount: workflow.stenosis || 0,
      combinedCount: workflow.combined || 0,
      otherWorkflowCount: workflow.other || 0,
      branchesExtracted: data.branches_extracted || 0,
      branchesEvaluated: data.branches_evaluated || 0,
      experimentalReports: data.experimental_geometry_reports || 0,
      stenosisAnalysisCases:
        (workflow.stenosis || 0) + (workflow.combined || 0),
      processing: data.processing_analyses || 0,
      completed: data.completed_analyses || 0,
      failed: data.failed_analyses || 0,
      candidateTotal: candidateSummary.candidate_total || 0,
      casesWithCandidates: candidateSummary.cases_with_candidates || 0,
      casesWithoutCandidates: candidateSummary.cases_without_candidates || 0,
      availableModelCount: Object.values(data.available_models || {}).filter(Boolean).length,
      activity: Array.isArray(data.activity_by_day) ? data.activity_by_day : [],
      recentAnalyses: Array.isArray(data.recent_analyses)
        ? data.recent_analyses
        : [],
    };
  }, [summary]);

  // Latest five research cases
  const recentCases = Array.isArray(cases) ? cases.slice(0, 5) : [];

  const isLoading = casesLoading || summaryLoading;

  // ==========================================================
  // DASHBOARD UI
  // ==========================================================

  return (
    <div className="space-y-6">

      {error && (
        <div className="flex items-start justify-between gap-4 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <div>
            <p className="font-semibold">Unable to load research cases</p>
            <p className="mt-1 text-xs">{error}</p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              fetchCases();
              fetchSummary();
            }}
          >
            Retry
          </Button>
        </div>
      )}

      {summaryError && (
        <div className="flex items-start justify-between gap-4 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <div>
            <p className="font-semibold">Dashboard statistics unavailable</p>
            <p className="mt-1 text-xs">{summaryError}</p>
          </div>
          <Button variant="outline" size="sm" onClick={fetchSummary}>
            Retry
          </Button>
        </div>
      )}

      {/* =====================================================
          WELCOME BANNER
      ====================================================== */}

      <div className="bg-white rounded-xl border border-slate-200/90 p-5 sm:p-6 shadow-2xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">

          <div className="space-y-1.5 max-w-3xl">

            <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700 bg-blue-50 px-2.5 py-0.5 rounded-full border border-blue-200">
              <Sparkles className="w-3.5 h-3.5" />
              <span>Research Analytics Dashboard</span>
            </div>

            <h2 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
              Welcome back, {user?.name ? user.name.split(' ')[0] : 'Researcher'}
            </h2>

            <p className="text-sm text-slate-600 leading-relaxed">
              <strong>{PROJECT_TITLE}:</strong> An AI-assisted medical imaging platform for managing and analyzing 2D X-ray coronary angiography (XCA) scans using the <em>{DATASET_NAME}</em>.
            </p>

          </div>

          <div className="flex items-center gap-2.5 shrink-0 flex-wrap">

            <Button
              variant="outline"
              size="md"
              icon={FolderPlus}
              onClick={() => navigate('/cases/create')}
            >
              Create Case
            </Button>

            <Button
              variant="primary"
              size="md"
              icon={UploadCloud}
              onClick={() => navigate('/upload')}
            >
              Upload Scan
            </Button>

          </div>
        </div>
      </div>

      {/* =====================================================
          SECTION 1: RESEARCH OVERVIEW
      ====================================================== */}

      {summary ? (
      <>
      <section className="space-y-3">

        <div className="flex items-center justify-between">

          <div>
            <h3 className="text-base font-semibold text-slate-900">
              Research Overview
            </h3>

            <p className="text-xs text-slate-500 mt-0.5">
              Counts from this account's persisted cases, scans, and analysis runs
            </p>
          </div>

          <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-full border border-emerald-100">
            <CircleDot className="w-3 h-3" />
            Database-backed
          </span>

        </div>

        {isLoading ? (
          <LoadingState message="Calculating research statistics..." />
        ) : !summary ? (
          <p className="rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-500">
            Summary cards are hidden because the persisted dashboard summary could not be loaded.
          </p>
        ) : (

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

            <MetricCard
              title="Total Cases"
              value={analytics.total}
              description="Registered research cases"
              icon={Layers}
            />

            <MetricCard
              title="Uploaded Scans"
              value={analytics.totalScans}
              description="Persisted image records"
              icon={ScanLine}
              color="bg-blue-50 text-blue-600 border-blue-100"
            />

            <MetricCard
              title="Completed Analyses"
              value={analytics.completed}
              description="Completed saved runs"
              icon={GitBranch}
              color="bg-violet-50 text-violet-600 border-violet-100"
            />

            <MetricCard
              title="Processing"
              value={analytics.processing}
              description="Analysis runs in progress"
              icon={Activity}
              color="bg-emerald-50 text-emerald-600 border-emerald-100"
            />

            <MetricCard
              title="Failed Analyses"
              value={analytics.failed}
              description="Failed runs are not counted as completed"
              icon={AlertTriangle}
              color="bg-rose-50 text-rose-700 border-rose-200"
              valueColor="text-rose-700"
            />

            <MetricCard
              title="Experimental Candidate Regions"
              value={analytics.candidateTotal}
              description={`${analytics.casesWithCandidates} case(s) with saved candidates`}
              icon={Target}
              color="bg-amber-50 text-amber-700 border-amber-200"
              valueColor="text-amber-700"
            />

            <MetricCard
              title="Available Checkpoints"
              value={`${analytics.availableModelCount} / 2`}
              description="Existing configured model files"
              icon={BrainCircuit}
              color="bg-indigo-50 text-indigo-700 border-indigo-200"
            />

            <MetricCard
              title="Total Analyses"
              value={analytics.totalAnalyses}
              description="All saved analysis runs"
              icon={Activity}
            />

            <MetricCard
              title="Cases with zero candidates"
              value={analytics.casesWithoutCandidates}
              description="Completed detection output only; not a normal diagnosis"
              icon={CircleDot}
              color="bg-slate-100 text-slate-700 border-slate-200"
            />

          </div>
        )}

      </section>

      <section className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">
        <div className="mb-4">
          <h3 className="text-base font-semibold text-slate-900">
            Analysis Activity
          </h3>
          <p className="mt-1 text-xs text-slate-500">
            Actual saved analyses by UTC day and persisted status
          </p>
        </div>
        <AnalysisActivityChart series={analytics.activity} />
      </section>

      {/* =====================================================
          SECTION 2: MODEL PIPELINE
      ====================================================== */}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">

        {/* MODEL USAGE */}

        <section className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">

          <div className="flex items-center justify-between mb-5">

            <div>
              <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <BrainCircuit className="w-4 h-4 text-blue-600" />
                Model Usage Overview
              </h3>

              <p className="text-xs text-slate-500 mt-1">
                Distribution of recorded analysis modes
              </p>
            </div>

            <span className="text-xs font-semibold text-slate-500 bg-slate-100 px-2 py-1 rounded-md">
              {analytics.totalAnalyses} analyses
            </span>

          </div>

          {analytics.totalAnalyses === 0 ? (

            <div className="py-8 text-center text-sm text-slate-500">
              No analysis records are available yet.
            </div>

          ) : (

            <div className="space-y-5">

              <ModelUsageBar
                label="Syntax U-Net"
                count={analytics.syntaxCount}
                total={analytics.totalAnalyses}
                color="bg-blue-500"
              />

              <ModelUsageBar
                label="Attention U-Net V4"
                count={analytics.stenosisCount}
                total={analytics.totalAnalyses}
                color="bg-violet-500"
              />

              <ModelUsageBar
                label="Combined Analysis"
                count={analytics.combinedCount}
                total={analytics.totalAnalyses}
                color="bg-emerald-500"
              />
              {analytics.otherWorkflowCount > 0 && (
                <ModelUsageBar
                  label="Other / legacy model"
                  count={analytics.otherWorkflowCount}
                  total={analytics.totalAnalyses}
                  color="bg-slate-500"
                />
              )}

            </div>
          )}

          <div className="mt-5 pt-4 border-t border-slate-100">
            <p className="text-[11px] text-slate-400 leading-relaxed">
              Model usage counts all saved analysis runs, including failed runs.
              Combined analysis uses both Syntax U-Net and Attention U-Net V4.
            </p>
          </div>

        </section>

        {/* ANALYSIS PIPELINE */}

        <section className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">

          <div className="mb-5">

            <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
              <Layers className="w-4 h-4 text-blue-600" />
              Analysis Pipeline
            </h3>

            <p className="text-xs text-slate-500 mt-1">
              Overview of the research processing workflow
            </p>

          </div>

          <div className="space-y-3">

            <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-100">

              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-lg bg-blue-100 text-blue-600 flex items-center justify-center">
                  <FileImage className="w-4 h-4" />
                </div>

                <div>
                  <p className="text-sm font-semibold text-slate-800">
                    Image Segmentation
                  </p>

                  <p className="text-[11px] text-slate-500">
                    Syntax and stenosis model outputs
                  </p>
                </div>
              </div>

              <span className="text-sm font-bold text-slate-900">
                {analytics.segmentationCount}
              </span>

            </div>

            <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-100">

              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-lg bg-violet-100 text-violet-600 flex items-center justify-center">
                  <GitBranch className="w-4 h-4" />
                </div>

                <div>
                  <p className="text-sm font-semibold text-slate-800">
                    Geometry Analysis
                  </p>

                  <p className="text-[11px] text-slate-500">
                    Vessel branch measurements
                  </p>
                </div>
              </div>

              <span className="text-sm font-bold text-slate-900">
                {analytics.geometryCount}
              </span>

            </div>

            <div className="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-100">

              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-lg bg-emerald-100 text-emerald-600 flex items-center justify-center">
                  <Microscope className="w-4 h-4" />
                </div>

                <div>
                  <p className="text-sm font-semibold text-slate-800">
                    Stenosis / Combined Analysis
                  </p>

                  <p className="text-[11px] text-slate-500">
                    Cases using stenosis analysis mode
                  </p>
                </div>
              </div>

              <span className="text-sm font-bold text-slate-900">
                {analytics.stenosisAnalysisCases}
              </span>

            </div>

          </div>

        </section>

      </div>

      {/* =====================================================
          SECTION 3: GEOMETRY ANALYSIS INSIGHTS
      ====================================================== */}

      <section className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">

          <div>
            <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
              <Activity className="w-4 h-4 text-blue-600" />
              Geometry Analysis Insights
            </h3>

            <p className="text-xs text-slate-500 mt-1">
              Branch-level statistics from successful geometry reports
            </p>
          </div>

          <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-amber-700 bg-amber-50 px-2.5 py-1 rounded-full border border-amber-200">
            <ShieldAlert className="w-3.5 h-3.5" />
            Experimental Research
          </span>

        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">

          <div className="rounded-lg border border-slate-200 p-4">
            <p className="text-xs font-medium text-slate-500">
              Total Branches Extracted
            </p>

            <p className="text-2xl font-bold text-slate-900 mt-2">
              {analytics.branchesExtracted}
            </p>

            <p className="text-[11px] text-slate-400 mt-1">
              Across successful reports
            </p>
          </div>

          <div className="rounded-lg border border-slate-200 p-4">
            <p className="text-xs font-medium text-slate-500">
              Branches Evaluated
            </p>

            <p className="text-2xl font-bold text-blue-700 mt-2">
              {analytics.branchesEvaluated}
            </p>

            <p className="text-[11px] text-slate-400 mt-1">
              Branch-level measurement results
            </p>
          </div>

          <div className="rounded-lg border border-slate-200 p-4">
            <p className="text-xs font-medium text-slate-500">
              Experimental Reports
            </p>

            <p className="text-2xl font-bold text-amber-700 mt-2">
              {analytics.experimentalReports}
            </p>

            <p className="text-[11px] text-slate-400 mt-1">
              Reports marked experimental
            </p>
          </div>

        </div>

        <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">

          <div className="flex gap-2 items-start">

            <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />

            <p className="text-xs text-amber-800 leading-relaxed">
              <strong>Research limitation:</strong> Geometry measurements
              are experimental and pixel-based. They are not clinically
              validated and must not be interpreted as a medical diagnosis.
              Extracted branch counts and evaluated branch counts are
              operational statistics, not segmentation accuracy metrics.
            </p>

          </div>

        </div>

      </section>

      {/* =====================================================
          SECTION 4: RESEARCH ACTIVITY
      ====================================================== */}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">

        {/* CASE STATUS DISTRIBUTION */}

        <section className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">

          <div className="mb-5">

            <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
              <ChartColumn className="w-4 h-4 text-blue-600" />
              Research Activity
            </h3>

            <p className="text-xs text-slate-500 mt-1">
              Distribution of research case statuses
            </p>

          </div>

          <div className="space-y-4">

            <StatusDistribution
              label="Completed analyses"
              count={analytics.completed}
              total={analytics.totalAnalyses}
              color="bg-emerald-500"
            />

            <StatusDistribution
              label="Processing analyses"
              count={analytics.processing}
              total={analytics.totalAnalyses}
              color="bg-violet-500"
            />

            <StatusDistribution
              label="Failed analyses"
              count={analytics.failed}
              total={analytics.totalAnalyses}
              color="bg-rose-500"
            />

          </div>

          <div className="mt-5 pt-4 border-t border-slate-100 flex justify-between items-center">

            <span className="text-xs text-slate-500">
              Total saved analyses
            </span>

            <span className="text-sm font-bold text-slate-900">
              {analytics.totalAnalyses}
            </span>

          </div>

        </section>

        {/* PROCESSING SUMMARY */}

        <section className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">

          <div className="mb-5">

            <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2">
              <Activity className="w-4 h-4 text-blue-600" />
              Processing Summary
            </h3>

            <p className="text-xs text-slate-500 mt-1">
              Current research workflow status
            </p>

          </div>

          <div className="grid grid-cols-2 gap-3">

            <div className="p-3 rounded-lg bg-violet-50 border border-violet-100">
              <p className="text-xs text-violet-700 font-medium">
                In Progress
              </p>

              <p className="text-2xl font-bold text-violet-900 mt-1">
                {analytics.processing}
              </p>
            </div>

            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-100">
              <p className="text-xs text-emerald-700 font-medium">
                Completed
              </p>

              <p className="text-2xl font-bold text-emerald-900 mt-1">
                {analytics.completed}
              </p>
            </div>

            <div className="p-3 rounded-lg bg-rose-50 border border-rose-100">
              <p className="text-xs text-rose-700 font-medium">
                Failed
              </p>

              <p className="text-2xl font-bold text-rose-900 mt-1">
                {analytics.failed}
              </p>
            </div>

            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <p className="text-xs text-slate-600 font-medium">
                Total Analyses
              </p>
              <p className="text-2xl font-bold text-slate-900 mt-1">
                {analytics.totalAnalyses}
              </p>
            </div>

          </div>

          <div className="mt-5 p-3 rounded-lg border border-slate-200">

            <div className="flex items-center gap-2 mb-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-600" />

              <p className="text-sm font-semibold text-slate-800">
                Analysis Availability
              </p>
            </div>

            {/* Corrected spacing between the geometry count and "have" */}
            <p className="text-xs text-slate-500 leading-relaxed">
              {analytics.segmentationCount} completed analyses have stored
              segmentation records. {analytics.geometryCount} analyses have
              persisted geometry results.
            </p>

          </div>

        </section>

      </div>

      {/* =====================================================
          SECTION 5: MODEL EVALUATION NOTICE
      ====================================================== */}

      <section className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">

        <div className="flex items-start gap-3">

          <div className="w-10 h-10 rounded-lg bg-indigo-50 text-indigo-600 border border-indigo-100 flex items-center justify-center shrink-0">
            <BrainCircuit className="w-5 h-5" />
          </div>

          <div>

            <h3 className="text-sm font-semibold text-slate-900">
              Model Evaluation Metrics
            </h3>

            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Local training and evaluation files are present, but their split,
              checkpoint, threshold, and aggregation details need reconciliation
              before metrics can be presented as a verified model comparison.
              Individual uploaded scans are not validation metrics.
            </p>

            <div className="mt-3 inline-flex items-center gap-1.5 text-[11px] font-medium text-slate-600 bg-slate-100 px-2.5 py-1 rounded-full">
              <Clock className="w-3 h-3" />
              Evaluation evidence requires review
            </div>

          </div>

        </div>

      </section>

      </>
      ) : summaryLoading ? (
        <LoadingState message="Loading persisted dashboard analytics..." />
      ) : (
        <p className="rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-500">
          Analytics are unavailable until the dashboard summary API responds successfully.
        </p>
      )}

      {/* =====================================================
          SECTION 6: RECENT RESEARCH CASES
      ====================================================== */}

      <section className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">

        <div className="p-4 sm:p-5 border-b border-slate-200 flex items-center justify-between">

          <div>
            <h3 className="text-base font-semibold text-slate-900">
              Recent Research Cases
            </h3>

            <p className="text-xs text-slate-500 mt-0.5">
              Latest coronary angiography studies registered in the platform
            </p>
          </div>

          <Link
            to="/cases"
            className="text-xs font-semibold text-blue-600 hover:text-blue-800 flex items-center gap-1 group"
          >
            <span>View All Cases</span>

            <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
          </Link>

        </div>

        {isLoading ? (

          <LoadingState message="Retrieving recent cases..." />

        ) : recentCases.length === 0 ? (

          <div className="p-6">

            <EmptyState
              title="No research cases registered yet"
              description="Create a research case to begin logging coronary angiography images and tracking preprocessing."
              actionLabel="Create Your First Case"
              actionIcon={FolderPlus}
              onAction={() => navigate('/cases/create')}
            />

          </div>

        ) : (

          <div className="overflow-x-auto">

            <table className="w-full text-left text-sm text-slate-700">

              <thead className="bg-slate-50/80 text-[11px] uppercase tracking-wider font-semibold text-slate-500 border-b border-slate-200">

                <tr>
                  <th scope="col" className="py-3 px-4">Case ID</th>
                  <th scope="col" className="py-3 px-4">Case Name</th>
                  <th scope="col" className="py-3 px-4">Image Type</th>
                  <th scope="col" className="py-3 px-4">Date Added</th>
                  <th scope="col" className="py-3 px-4">Status</th>
                  <th scope="col" className="py-3 px-4 text-right">Action</th>
                </tr>

              </thead>

              <tbody className="divide-y divide-slate-100">

                {recentCases.map((c) => (

                  <tr
                    key={c.id}
                    className="hover:bg-slate-50/70 transition-colors"
                  >

                    <td className="py-3.5 px-4 font-mono font-medium text-blue-600 text-xs">
                      {c.id}
                    </td>

                    <td className="py-3.5 px-4">

                      <div className="font-medium text-slate-900 truncate max-w-xs">
                        {c.name}
                      </div>

                      <div className="text-xs text-slate-400 truncate max-w-xs">
                        {c.targetRegion}
                      </div>

                    </td>

                    <td className="py-3.5 px-4 text-xs text-slate-600">

                      <span className="inline-flex items-center gap-1 bg-slate-100 px-2 py-0.5 rounded text-slate-700 font-medium">

                        <FileImage className="w-3 h-3 text-slate-400" />

                        {c.imageType}

                      </span>

                    </td>

                    <td className="py-3.5 px-4 text-xs text-slate-500">
                      {formatDateShort(c.createdAt)}
                    </td>

                    <td className="py-3.5 px-4">
                      <StatusBadge status={c.status} />
                    </td>

                    <td className="py-3.5 px-4 text-right">

                      <Button
                        variant="outline"
                        size="sm"
                        icon={Eye}
                        onClick={() => navigate(`/cases/${c.id}`)}
                      >
                        Details
                      </Button>

                    </td>

                  </tr>

                ))}

              </tbody>

            </table>

          </div>

        )}

      </section>

      <section className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 p-4 sm:p-5">
          <div>
            <h3 className="text-base font-semibold text-slate-900">
              Recent Analyses
            </h3>
            <p className="mt-0.5 text-xs text-slate-500">
              Latest persisted runs for this account
            </p>
          </div>
          <Link
            to="/cases"
            className="flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-800"
          >
            View cases <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        {summaryLoading ? (
          <LoadingState message="Loading recent analyses..." />
        ) : analytics.recentAnalyses.length === 0 ? (
          <p className="p-6 text-center text-sm text-slate-500">
            No saved analyses are available yet.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-700">
              <thead className="border-b border-slate-200 bg-slate-50/80 text-[11px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th scope="col" className="px-4 py-3">Analysis</th>
                  <th scope="col" className="px-4 py-3">Case</th>
                  <th scope="col" className="px-4 py-3">Workflow</th>
                  <th scope="col" className="px-4 py-3">Status</th>
                  <th scope="col" className="px-4 py-3">Date (UTC)</th>
                  <th scope="col" className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {analytics.recentAnalyses.map((analysis) => (
                  <tr key={analysis.analysis_id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-mono text-xs">
                      {analysis.analysis_id}
                    </td>
                    <td className="px-4 py-3">
                      <span className="font-medium text-slate-900">
                        {analysis.case_name}
                      </span>
                      <span className="ml-2 text-xs text-slate-500">
                        #{analysis.case_id}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs">{analysis.model_name}</td>
                    <td className="px-4 py-3 text-xs capitalize">
                      {analysis.analysis_status}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {analysis.created_at
                        ? new Date(analysis.created_at).toLocaleString()
                        : 'Not recorded'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        variant="outline"
                        size="sm"
                        icon={Eye}
                        onClick={() => navigate(`/cases/${analysis.case_id}`)}
                      >
                        Open case
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

    </div>
  );
}