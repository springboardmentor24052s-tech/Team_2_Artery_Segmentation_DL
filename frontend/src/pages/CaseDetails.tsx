
import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  FileImage,
  UploadCloud,
  Cpu,
  CheckCircle2,
  AlertTriangle,
  Calendar,
  Bot,
  Layers,
  WandSparkles,
  RefreshCw,
  Activity,
  GitBranch,
  MapPin,
  Target,
  Download,
  Pencil,
  Trash2,
  Save,
  X,
} from 'lucide-react';

import Button from '../components/Button';
import ProtectedArtifactImage from '../components/ProtectedArtifactImage';
import StatusBadge from '../components/StatusBadge';
import LoadingState from '../components/LoadingState';
import { useCases } from '../context/CaseContext';
import { caseService } from '../services/caseService';
import { formatDate, formatBytes } from '../utils/formatters';

const BACKEND_URL =
  import.meta.env.VITE_BACKEND_URL || 'http://127.0.0.1:8000';

const MODEL_LABELS = {
  syntax: 'Syntax U-Net',
  stenosis: 'Attention U-Net V4',
};

const EMPTY_GEOMETRY = {
  syntax: {
    postprocessing: null,
    centerline: null,
    stenosisReport: null,
  },
  stenosis: {
    postprocessing: null,
    centerline: null,
    stenosisReport: null,
  },
};

const getModelTypes = (modelType) => {
  const value = String(modelType || 'syntax').toLowerCase();

  if (
    value === 'combined' ||
    (value.includes('syntax') && value.includes('stenosis'))
  ) {
    return ['syntax', 'stenosis'];
  }

  return [value.includes('stenosis') ? 'stenosis' : 'syntax'];
};

const makeBackendUrl = (path) => {
  if (!path) return null;

  if (/^https?:\/\//i.test(path)) {
    return path;
  }

  return `${BACKEND_URL}${path.startsWith('/') ? path : `/${path}`}`;
};

const formatNumber = (value, digits = 2) => {
  return typeof value === 'number'
    ? value.toFixed(digits)
    : '—';
};

const downloadStenosisCsv = (report, fallbackImageId) => {
  const results = Array.isArray(report?.results) ? report.results : [];

  if (!results.length) return;

  const columns = [
    'image_id',
    'branch_id',
    'branch_length',
    'candidate_count',
    'candidate_position',
    'x',
    'y',
    'minimum_diameter_pixels',
    'left_reference_pixels',
    'right_reference_pixels',
    'reference_diameter_pixels',
    'reference_asymmetry_percent',
    'estimated_narrowing_percent',
    'severity',
    'classification_type',
    'thresholds',
    'clinically_validated',
    'reference_quality',
  ];

  const escapeCsv = (value) => {
    if (value === null || value === undefined) return '';
    const text = String(value);
    return /[",\r\n]/.test(text)
      ? `"${text.replace(/"/g, '""')}"`
      : text;
  };

  const rows = results.map((branch) => {
    const candidate =
      branch.deepest_candidate ||
      branch.deepestCandidate ||
      branch;

    const classification = candidate.severity_classification || {};

    return [
      report.image_id || report.imageId || fallbackImageId,
      branch.branch_id ?? branch.branchId,
      branch.branch_length ?? branch.branchLength,
      branch.candidate_count ?? branch.candidateCount,
      candidate.position,
      candidate.x,
      candidate.y,
      candidate.minimum_diameter_pixels,
      candidate.left_reference_pixels,
      candidate.right_reference_pixels,
      candidate.reference_diameter_pixels,
      candidate.reference_asymmetry_percent,
      candidate.estimated_narrowing_percent ??
        candidate.narrowing_percentage ??
        candidate.narrowing_percent ??
        candidate.stenosis_percentage,
      classification.severity ?? candidate.severity,
      classification.classification_type,
      typeof classification.thresholds === 'object'
        ? JSON.stringify(classification.thresholds)
        : classification.thresholds,
      classification.clinically_validated,
      candidate.reference_quality ??
        candidate.quality_label ??
        branch.reference_quality ??
        branch.quality_label,
    ].map(escapeCsv);
  });

  const csv = [
    columns.map(escapeCsv).join(','),
    ...rows.map((row) => row.join(','),
    ),
  ].join('\r\n');

  const blob = new Blob(['\uFEFF', csv], {
    type: 'text/csv;charset=utf-8;',
  });

  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');

  const safeImageId = String(
    report.image_id ||
    report.imageId ||
    fallbackImageId ||
    'case'
  ).replace(/[^a-zA-Z0-9_-]/g, '_');

  link.href = url;
  link.download = `${safeImageId}_stenosis_research_report.csv`;

  document.body.appendChild(link);
  link.click();
  link.remove();

  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
};

const downloadStenosisJson = (report, fallbackImageId) => {
  if (!report || typeof report !== 'object') return;

  const json = JSON.stringify(report, null, 2);

  const blob = new Blob([json], {
    type: 'application/json;charset=utf-8;',
  });

  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');

  const safeImageId = String(
    report.image_id ||
    report.imageId ||
    fallbackImageId ||
    'case'
  ).replace(/[^a-zA-Z0-9_-]/g, '_');

  link.href = url;
  link.download = `${safeImageId}_stenosis_research_report.json`;

  document.body.appendChild(link);
  link.click();
  link.remove();

  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
};

function ImagePanel({
  title,
  icon: Icon = FileImage,
  src,
  alt,
  description,
}) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-3">
      <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
        <Icon className="w-4 h-4 text-blue-600" />
        {title}
      </h3>

      {src ? (
        <div className="rounded-lg overflow-hidden border border-slate-200 bg-black p-2">
          <ProtectedArtifactImage
            src={src}
            alt={alt || title}
            className="w-full max-h-[420px] object-contain mx-auto"
          />
        </div>
      ) : (
        <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-10 text-center">
          <FileImage className="w-8 h-8 mx-auto text-slate-400 mb-2" />
          <p className="text-sm text-slate-500">
            Image not available
          </p>
        </div>
      )}

      {description && (
        <p className="text-xs text-slate-500">
          {description}
        </p>
      )}
    </div>
  );
}

function ErrorMessage({ message }) {
  if (!message) return null;

  return (
    <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
      {message}
    </div>
  );
}

function MetricCard({ label, value, suffix = '' }) {
  return (
    <div className="rounded-lg bg-slate-50 border p-3">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-xl font-bold mt-1">
        {value !== null && value !== undefined
          ? `${typeof value === 'number'
              ? value.toLocaleString()
              : value}${suffix}`
          : '—'}
      </p>
    </div>
  );
}

export default function CaseDetails() {
  const { id } = useParams();
  const navigate = useNavigate();

  const { cases, isLoading, updateCase, deleteCase } = useCases();

  const caseRecord = cases.find((item) => String(item.id) === String(id));
  const [analysisOptions, setAnalysisOptions] = useState([]);
  const [analysisOptionsCaseId, setAnalysisOptionsCaseId] = useState('');
  const [selectedReportAnalysisId, setSelectedReportAnalysisId] = useState('');
  const [selectedAnalysisRecord, setSelectedAnalysisRecord] = useState(null);
  const [selectedAnalysisLoading, setSelectedAnalysisLoading] = useState(false);
  const [selectedAnalysisError, setSelectedAnalysisError] = useState('');
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState('');

  const analysisCaseId = caseRecord?.numericId || caseRecord?.id;
  const latestSavedAnalysisId = caseRecord?.latestAnalysis?.analysis_id;
  const selectedAnalysisId =
    analysisOptionsCaseId === String(caseRecord?.id)
      ? selectedReportAnalysisId
      : String(latestSavedAnalysisId || '');

  useEffect(() => {
    if (!analysisCaseId || !caseRecord?.id) return undefined;

    let active = true;
    setAnalysisOptionsCaseId('');
    setAnalysisOptions([]);
    caseService
      .getCaseAnalyses(analysisCaseId)
      .then((analyses) => {
        if (!active) return;
        setAnalysisOptions(analyses);
        setAnalysisOptionsCaseId(String(caseRecord.id));
        setReportError('');
        const preferred =
          analyses.find(
            (item) =>
              String(item.analysis_id) === String(latestSavedAnalysisId)
          ) || analyses[0];
        setSelectedReportAnalysisId(
          preferred ? String(preferred.analysis_id) : ''
        );
      })
      .catch((error) => {
        if (active) {
          setAnalysisOptions([]);
          setAnalysisOptionsCaseId(String(caseRecord.id));
          setSelectedReportAnalysisId('');
          setReportError(
            error.message || 'Saved analyses could not be loaded.'
          );
        }
      });

    return () => {
      active = false;
    };
  }, [analysisCaseId, caseRecord?.id, latestSavedAnalysisId]);

  useEffect(() => {
    if (!analysisCaseId || !selectedAnalysisId) {
      setSelectedAnalysisRecord(null);
      setSelectedAnalysisLoading(false);
      return undefined;
    }

    let active = true;
    setSelectedAnalysisLoading(true);
    setSelectedAnalysisError('');
    caseService
      .getCaseAnalysis(analysisCaseId, selectedAnalysisId)
      .then((analysis) => {
        if (active) {
          setSelectedAnalysisRecord({
            ...analysis,
            caseId: String(caseRecord?.id),
          });
        }
      })
      .catch((error) => {
        if (active) {
          setSelectedAnalysisRecord(null);
          setSelectedAnalysisError(
            error.message || 'The selected analysis could not be loaded.'
          );
        }
      })
      .finally(() => {
        if (active) setSelectedAnalysisLoading(false);
      });

    return () => {
      active = false;
    };
  }, [analysisCaseId, caseRecord?.id, selectedAnalysisId]);

  const selectedAnalysis =
    selectedAnalysisRecord?.caseId === String(caseRecord?.id) &&
    String(selectedAnalysisRecord?.analysis_id) ===
      String(selectedAnalysisId)
      ? selectedAnalysisRecord
      : null;
  const latestAnalysisResult =
    String(selectedAnalysisId) === String(latestSavedAnalysisId)
      ? caseRecord?.latestAnalysis?.result
      : null;
  const selectedAnalysisResult =
    selectedAnalysis?.result || latestAnalysisResult || null;
  const selectedAnalysisSummary =
    selectedAnalysis ||
    analysisOptions.find(
      (item) => String(item.analysis_id) === String(selectedAnalysisId)
    ) ||
    null;
  const caseData = caseRecord && selectedAnalysisId
    ? {
        ...caseRecord,
        latestAnalysis:
          selectedAnalysisSummary || caseRecord.latestAnalysis,
        file: selectedAnalysisResult?.file || null,
        preprocessing: selectedAnalysisResult?.preprocessing || null,
        segmentation:
          selectedAnalysisResult?.caseSegmentation ||
          selectedAnalysisResult?.segmentation ||
          null,
        geometryResults:
          selectedAnalysisResult?.geometryResults || null,
      }
    : caseRecord;
  const segmentation = caseData?.segmentation;

  const imageId = segmentation?.imageId;

  const savedModelType =
    segmentation?.modelType ||
    segmentation?.model_type ||
    segmentation?.selectedModel ||
    'syntax';

  const modelTypes = getModelTypes(savedModelType);
  const isCombined = modelTypes.length === 2;

  const hasUploadedFile = Boolean(caseData?.file);

  const hasSegmentation = Boolean(
    imageId &&
    (
      segmentation?.maskUrl ||
      segmentation?.syntaxSegmentation?.mask_url ||
      segmentation?.stenosisSegmentation?.mask_url
    )
  );

  // --------------------------------------------------
  // IMAGE URLS
  // --------------------------------------------------

  const originalImageUrl = makeBackendUrl(
    segmentation?.originalImageUrl
  );

  const syntaxMaskUrl = makeBackendUrl(
    segmentation?.syntaxSegmentation?.mask_url ||
    (modelTypes.includes('syntax')
      ? segmentation?.maskUrl
      : null)
  );
  const syntaxOverlayUrl = makeBackendUrl(
    segmentation?.syntaxSegmentation?.overlay_url
  );

  const stenosisMaskUrl = makeBackendUrl(
    segmentation?.stenosisSegmentation?.mask_url ||
    segmentation?.stenosisMaskUrl ||
    (
      modelTypes.length === 1 &&
      modelTypes[0] === 'stenosis'
        ? segmentation?.maskUrl
        : null
    )
  );

  const probabilityMapUrl = makeBackendUrl(
    segmentation?.stenosisSegmentation?.probability_map_url ||
    segmentation?.probabilityMapUrl
  );

  const localizedImageUrl = makeBackendUrl(
    segmentation?.localization?.localized_image_url ||
    segmentation?.localizedImageUrl
  );

  // --------------------------------------------------
  // STATE
  // --------------------------------------------------

  const [geometry, setGeometry] = useState(EMPTY_GEOMETRY);

  const [activeModel, setActiveModel] = useState(
    modelTypes[0] || 'syntax'
  );

  const [loadingAction, setLoadingAction] = useState({});
  const [actionErrors, setActionErrors] = useState({});
  const [isEditingCase, setIsEditingCase] = useState(false);
  const [caseActionLoading, setCaseActionLoading] = useState(false);
  const [caseActionError, setCaseActionError] = useState('');
  const [editForm, setEditForm] = useState(null);

  const [gradCamLoading, setGradCamLoading] = useState(false);
  const [gradCamError, setGradCamError] = useState('');
  const [gradCamData, setGradCamData] = useState(null);
  const [gradCamFile, setGradCamFile] = useState(null);
  // --------------------------------------------------
  // RESTORE SAVED GEOMETRY RESULTS
  // --------------------------------------------------

  useEffect(() => {
    if (!caseData) return;

    // Reports generated from the Case Details page.
    const saved = caseData.geometryResults || {};

    // Reports generated automatically during Upload Scan.
    const uploadReport =
      caseData.segmentation?.geometryAnalysis;

    // Normalize the Upload Scan report structure.
    const normalizedUploadReport =
      uploadReport?.success
        ? {
            ...uploadReport,

            image_id:
              uploadReport.image_id ||
              uploadReport.imageId ||
              caseData.segmentation?.imageId,

            results:
              uploadReport.results ||
              uploadReport.report?.results ||
              [],
          }
        : null;

    setGeometry({
      syntax: {
        ...EMPTY_GEOMETRY.syntax,
        ...(saved.syntax || {}),

        // Prefer the report generated in Case Details.
        // Otherwise, use the report generated during Upload Scan.
        stenosisReport:
          saved.syntax?.stenosisReport ||
          normalizedUploadReport ||
          null,
      },

      stenosis: {
        ...EMPTY_GEOMETRY.stenosis,
        ...(saved.stenosis || {}),
      },
    });
  }, [
    caseData?.id,
    caseData?.geometryResults,
    caseData?.segmentation?.geometryAnalysis,
  ]);

  // Keep active model valid when case/model changes.
  useEffect(() => {
    if (!modelTypes.includes(activeModel)) {
      setActiveModel(modelTypes[0] || 'syntax');
    }
  }, [savedModelType]);

  // --------------------------------------------------
  // SAVE RESULTS TO CASE
  // --------------------------------------------------

  const saveGeometryResult = async (
    modelType,
    resultKey,
    result
  ) => {
    const nextGeometry = {
      ...geometry,
      [modelType]: {
        ...geometry[modelType],
        [resultKey]: result,
      },
    };

    setGeometry(nextGeometry);

  };

  // --------------------------------------------------
  // API REQUEST HELPER
  // --------------------------------------------------

  const callAnalysisEndpoint = async (modelType, action, operation) => {
    const analysisId =
      caseData?.latestAnalysis?.analysis_id ||
      caseData?.segmentation?.analysisId;
    if (!analysisId) {
      setActionErrors((previous) => ({
        ...previous,
        [`${modelType}-${action}`]:
          'A completed saved analysis is required for this geometry operation.',
      }));
      return;
    }

    const key = `${modelType}-${action}`;

    setLoadingAction((previous) => ({
      ...previous,
      [key]: true,
    }));

    setActionErrors((previous) => ({
      ...previous,
      [key]: '',
    }));

    try {
      const data = await caseService.runGeometryAction(
        caseData.id,
        analysisId,
        operation,
        modelType
      );

      const resultKey =
        action === 'postprocessing'
          ? 'postprocessing'
          : 'centerline';

      await saveGeometryResult(
        modelType,
        resultKey,
        data
      );
    } catch (error) {
      setActionErrors((previous) => ({
        ...previous,
        [key]:
          error.message ||
          `${action} failed.`,
      }));
    } finally {
      setLoadingAction((previous) => ({
        ...previous,
        [key]: false,
      }));
    }
  };

  // --------------------------------------------------
  // POST-PROCESSING
  // --------------------------------------------------

  const runPostprocessing = (modelType) => {
    return callAnalysisEndpoint(
      modelType,
      'postprocessing',
      'postprocessing'
    );
  };

  // --------------------------------------------------
  // CENTERLINE
  // --------------------------------------------------

  const runCenterline = (modelType) => {
    return callAnalysisEndpoint(
      modelType,
      'centerline',
      'centerline'
    );
  };

  // --------------------------------------------------
  // STENOSIS PERCENTAGE ESTIMATION
  // --------------------------------------------------

  const runStenosisReport = async () => {
    const key = 'syntax-stenosis-report';

    setLoadingAction((previous) => ({
      ...previous,
      [key]: true,
    }));

    setActionErrors((previous) => ({
      ...previous,
      [key]: '',
    }));

    try {
      const analysisId =
        caseData?.latestAnalysis?.analysis_id ||
        caseData?.segmentation?.analysisId;
      if (!analysisId) {
        throw new Error(
          'A completed saved analysis is required for stenosis estimation.'
        );
      }
      const data = await caseService.runGeometryAction(
        caseData.id,
        analysisId,
        'stenosis-report',
        'syntax'
      );

      await saveGeometryResult(
        'syntax',
        'stenosisReport',
        data
      );
    } catch (error) {
      setActionErrors((previous) => ({
        ...previous,
        [key]:
          error.message ||
          'Stenosis percentage estimation failed.',
      }));
    } finally {
      setLoadingAction((previous) => ({
        ...previous,
        [key]: false,
      }));
    }
  };

  // --------------------------------------------------
  // GRAD-CAM
  // --------------------------------------------------

  const runGradCam = async () => {
    if (!gradCamFile) {
      setGradCamError(
        'Select the original PNG or JPG image to generate Grad-CAM.'
      );
      return;
    }

    setGradCamLoading(true);
    setGradCamError('');
    setGradCamData(null);

    try {
      const analysisId =
        caseData?.latestAnalysis?.analysis_id ||
        caseData?.segmentation?.analysisId;
      if (!analysisId) {
        throw new Error(
          'A completed saved analysis is required for Grad-CAM.'
        );
      }

      const data = await caseService.generateGradCam(
        caseData.id,
        analysisId,
        gradCamFile
      );
      setGradCamData(data);
    } catch (error) {
      setGradCamError(
        error.message ||
        'Grad-CAM generation failed.'
      );
    } finally {
      setGradCamLoading(false);
    }
  };

  const downloadPdfReport = async () => {
    if (!selectedReportAnalysisId) {
      setReportError('Select a saved analysis before downloading its report.');
      return;
    }

    setReportLoading(true);
    setReportError('');
    try {
      await caseService.downloadAnalysisReport(
        caseData.numericId || caseData.id,
        selectedReportAnalysisId
      );
    } catch (error) {
      setReportError(
        error.message || 'The PDF report could not be downloaded.'
      );
    } finally {
      setReportLoading(false);
    }
  };

  const startEditingCase = () => {
    setEditForm({
      name: caseData.name,
      targetRegion: caseData.targetRegion || '',
      imageModality: caseData.imageModality || '',
      description: caseData.description || '',
      notes: caseData.notes || '',
    });
    setCaseActionError('');
    setIsEditingCase(true);
  };

  const saveCaseChanges = async (event) => {
    event.preventDefault();
    if (!editForm) return;

    setCaseActionLoading(true);
    setCaseActionError('');
    try {
      await updateCase(caseData.id, editForm);
      setIsEditingCase(false);
    } catch (error) {
      setCaseActionError(error.message || 'The case could not be updated.');
    } finally {
      setCaseActionLoading(false);
    }
  };

  const removeCase = async () => {
    const confirmed = window.confirm(
      `Delete "${caseData.name}" and its stored images and results? This cannot be undone.`
    );
    if (!confirmed) return;

    setCaseActionLoading(true);
    setCaseActionError('');
    try {
      await deleteCase(caseData.id);
      navigate('/cases', { replace: true });
    } catch (error) {
      setCaseActionError(error.message || 'The case could not be deleted.');
      setCaseActionLoading(false);
    }
  };

  // --------------------------------------------------
  // LOADING AND NOT FOUND
  // --------------------------------------------------

  if (isLoading) {
    return (
      <LoadingState message="Loading research case details..." />
    );
  }

  if (!caseData) {
    return (
      <div className="max-w-2xl mx-auto py-12 text-center space-y-4">
        <AlertTriangle className="w-10 h-10 text-rose-600 mx-auto" />

        <h2 className="text-xl font-bold text-slate-800">
          Case Not Found
        </h2>

        <p className="text-sm text-slate-500">
          The requested research case does not exist.
        </p>

        <Button
          variant="outline"
          size="sm"
          icon={ArrowLeft}
          onClick={() => navigate('/cases')}
        >
          Return to Case History
        </Button>
      </div>
    );
  }

  // --------------------------------------------------
  // CURRENT GEOMETRY RESULTS
  // --------------------------------------------------

  const currentGeometry =
    geometry[activeModel] || EMPTY_GEOMETRY[activeModel];

  const postprocessData =
    currentGeometry?.postprocessing;

  const centerlineData =
    currentGeometry?.centerline;

  const stenosisReport =
    geometry[activeModel]?.stenosisReport ||
    geometry.syntax?.stenosisReport;

  const postprocessStats =
    postprocessData?.statistics;

  const centerlineStats =
    centerlineData?.statistics;

  const diameterStats =
    centerlineStats?.diameter_statistics;

  const cleanedMaskUrl = makeBackendUrl(
    postprocessData?.cleaned_mask_url
  );

  const centerlineImageUrl = makeBackendUrl(
    centerlineData?.centerline_url
  );
  const centerlineOverlayUrl = makeBackendUrl(
    centerlineData?.centerline_overlay_url
  );
  const centerlineMaskOverlayUrl = makeBackendUrl(
    centerlineData?.centerline_mask_overlay_url
  );
  const preprocessingStages = Array.isArray(
    caseData?.preprocessing?.stages
  )
    ? caseData.preprocessing.stages
    : [];

  // --------------------------------------------------
  // UI
  // --------------------------------------------------

  return (
    <div className="space-y-6">

      {/* NAVIGATION */}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={() => navigate('/cases')}
          className="flex items-center gap-2 text-sm text-slate-500 hover:text-slate-900"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Case History
        </button>

        <div className="flex gap-2">
          {!hasUploadedFile && (
            <Button
              variant="primary"
              size="sm"
              icon={UploadCloud}
              onClick={() =>
                navigate(`/upload?caseId=${caseData.id}`)
              }
            >
              Upload Scan
            </Button>
          )}

          <Button
            variant="outline"
            size="sm"
            icon={Cpu}
            onClick={() => navigate('/preprocessing')}
          >
            Preprocessing Status
          </Button>
        </div>
      </div>

      {/* CASE INFORMATION */}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
        <div className="flex flex-wrap justify-end gap-2 mb-4">
          {isEditingCase ? (
            <Button
              variant="outline"
              size="sm"
              icon={X}
              disabled={caseActionLoading}
              onClick={() => setIsEditingCase(false)}
            >
              Cancel Edit
            </Button>
          ) : (
            <>
              <Button
                variant="outline"
                size="sm"
                icon={Pencil}
                onClick={startEditingCase}
              >
                Edit Case
              </Button>
              <Button
                variant="outline"
                size="sm"
                icon={Trash2}
                disabled={caseActionLoading}
                onClick={removeCase}
                className="border-rose-200 text-rose-700 hover:bg-rose-50"
              >
                Delete Case
              </Button>
            </>
          )}
        </div>

        {caseActionError && <ErrorMessage message={caseActionError} />}

        {isEditingCase && editForm ? (
          <form onSubmit={saveCaseChanges} className="space-y-4">
            <label className="block space-y-1">
              <span className="text-xs font-medium text-slate-600">Case name</span>
              <input
                required
                maxLength={150}
                value={editForm.name}
                onChange={(event) =>
                  setEditForm({ ...editForm, name: event.target.value })
                }
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </label>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <label className="block space-y-1">
                <span className="text-xs font-medium text-slate-600">Target vessel</span>
                <input
                  maxLength={100}
                  value={editForm.targetRegion}
                  onChange={(event) =>
                    setEditForm({ ...editForm, targetRegion: event.target.value })
                  }
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </label>
              <label className="block space-y-1">
                <span className="text-xs font-medium text-slate-600">Imaging modality</span>
                <input
                  maxLength={50}
                  value={editForm.imageModality}
                  onChange={(event) =>
                    setEditForm({ ...editForm, imageModality: event.target.value })
                  }
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </label>
            </div>

            <label className="block space-y-1">
              <span className="text-xs font-medium text-slate-600">Description</span>
              <textarea
                maxLength={2000}
                rows={3}
                value={editForm.description}
                onChange={(event) =>
                  setEditForm({ ...editForm, description: event.target.value })
                }
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </label>

            <label className="block space-y-1">
              <span className="text-xs font-medium text-slate-600">Research notes</span>
              <textarea
                maxLength={2000}
                rows={3}
                value={editForm.notes}
                onChange={(event) =>
                  setEditForm({ ...editForm, notes: event.target.value })
                }
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </label>

            <Button
              type="submit"
              variant="primary"
              size="sm"
              icon={Save}
              disabled={caseActionLoading}
            >
              {caseActionLoading ? 'Saving...' : 'Save Case Changes'}
            </Button>
          </form>
        ) : (
          <>
        <div className="flex flex-wrap items-center gap-3 mb-3">
          <span className="text-xs font-bold text-blue-700 bg-blue-50 px-3 py-1 rounded-md">
            {caseData.id}
          </span>

          <StatusBadge status={caseData.status} />

          <span className="text-xs text-slate-500">
            <Calendar className="w-3 h-3 inline mr-1" />
            {formatDate(caseData.createdAt)}
          </span>
        </div>

        <h2 className="text-2xl font-bold text-slate-900">
          {caseData.name}
        </h2>

        <p className="text-sm text-slate-600 mt-2">
          {caseData.description || 'No description provided.'}
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-6 pt-5 border-t border-slate-100">
          <div>
            <p className="text-xs text-slate-400">
              Target Vessel
            </p>
            <p className="text-sm font-medium mt-1">
              {caseData.targetRegion || 'Full Coronary Tree'}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-400">
              Imaging Modality
            </p>
            <p className="text-sm font-medium mt-1">
              {caseData.imageModality ||
                'X-ray Coronary Angiography'}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-400">
              File Status
            </p>
            <p className="text-sm font-medium mt-1">
              {hasUploadedFile
                ? 'Scan Attached'
                : 'Awaiting Image'}
            </p>
          </div>

          <div>
            <p className="text-xs text-slate-400">
              Research Notes
            </p>
            <p className="text-sm font-medium mt-1">
              {caseData.notes || 'No notes available'}
            </p>
          </div>
        </div>
            </>
          )}
        </div>

      {/* ANALYSIS RESULTS */}

      {analysisOptionsCaseId === String(caseData.id) &&
        (analysisOptions.length > 0 || reportError) && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-3">
          {analysisOptions.length > 0 && (
            <>
              <div className="flex flex-wrap items-end gap-3">
                <label className="flex-1 min-w-[220px] space-y-1">
                  <span className="block text-xs font-medium text-slate-600">
                    Analysis results and PDF report
                  </span>
                  <select
                    value={selectedReportAnalysisId}
                    onChange={(event) => {
                      setSelectedReportAnalysisId(event.target.value);
                      setReportError('');
                    }}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    {analysisOptions.map((analysis) => (
                      <option
                        key={analysis.analysis_id}
                        value={analysis.analysis_id}
                      >
                        {`Analysis ${analysis.analysis_id} - ${analysis.model_name} - ${analysis.analysis_status}`}
                      </option>
                    ))}
                  </select>
                </label>
                <Button
                  variant="primary"
                  size="sm"
                  icon={Download}
                  disabled={reportLoading || !selectedReportAnalysisId}
                  onClick={downloadPdfReport}
                >
                  {reportLoading ? 'Generating PDF...' : 'Download PDF Report'}
                </Button>
              </div>
              <p className="text-xs text-slate-500">
                The result panels and PDF both use this exact saved analysis.
              </p>
              {selectedAnalysisSummary && (
                <p className="text-xs text-slate-600">
                  Showing analysis {selectedAnalysisSummary.analysis_id}:{' '}
                  {selectedAnalysisSummary.model_name} (
                  {selectedAnalysisSummary.analysis_status}).
                </p>
              )}
            </>
          )}
          <ErrorMessage message={reportError} />
          <ErrorMessage message={selectedAnalysisError} />
        </div>
      )}

      {selectedAnalysisLoading && !selectedAnalysisResult && (
        <LoadingState message="Loading the selected saved analysis..." />
      )}

      {hasSegmentation ? (
        <>

          {/* ANALYSIS SUMMARY */}

          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                  <Activity className="w-5 h-5 text-blue-600" />
                  Analysis Results
                </h3>

                <p className="text-xs text-slate-500 mt-1">
                  Image ID:{' '}
                  <span className="font-mono">
                    {imageId}
                  </span>
                </p>
              </div>

              <span className="text-xs rounded-full bg-slate-100 px-3 py-1 text-slate-700">
                {isCombined
                  ? 'Combined analysis'
                  : MODEL_LABELS[modelTypes[0]]}
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              <div className="rounded-lg bg-slate-50 border p-3">
                <p className="text-xs text-slate-500">
                  Selected workflow
                </p>

                <p className="text-sm font-semibold mt-1">
                  {isCombined
                    ? 'Syntax + Stenosis'
                    : MODEL_LABELS[modelTypes[0]]}
                </p>
              </div>

              <div className="rounded-lg bg-slate-50 border p-3">
                <p className="text-xs text-slate-500">
                  Syntax foreground pixels
                </p>

                <p className="text-sm font-semibold mt-1">
                  {segmentation.syntaxSegmentation
                    ?.foreground_pixels?.toLocaleString?.() ??
                    (
                      modelTypes[0] === 'syntax'
                        ? segmentation.foregroundPixels
                            ?.toLocaleString?.()
                        : '—'
                    )}
                </p>
              </div>

              <div className="rounded-lg bg-slate-50 border p-3">
                <p className="text-xs text-slate-500">
                  Stenosis foreground pixels
                </p>

                <p className="text-sm font-semibold mt-1">
                  {segmentation.stenosisSegmentation
                    ?.foreground_pixels?.toLocaleString?.() ??
                    (
                      modelTypes[0] === 'stenosis'
                        ? segmentation.foregroundPixels
                            ?.toLocaleString?.()
                        : '—'
                    )}
                </p>
              </div>
            </div>
          </div>

          {/* PREPROCESSING RESULTS */}

          <section className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                Preprocessing Results
              </h3>
              <p className="text-xs text-slate-500 mt-1">
                Only stages executed by the saved model pipeline are shown.
              </p>
            </div>

            {preprocessingStages.length > 0 ? (
              <>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {preprocessingStages.map((stage) => (
                    <ImagePanel
                      key={stage.name}
                      title={stage.label || stage.name}
                      src={makeBackendUrl(stage.image_url)}
                      alt={`${stage.label || stage.name} preprocessing output`}
                      description={stage.description}
                    />
                  ))}
                </div>
                <div className="rounded-lg bg-slate-50 border p-3 text-xs text-slate-600 space-y-1">
                  <p>
                    <strong>Normalization:</strong>{' '}
                    {caseData.preprocessing.normalization || 'Not recorded'}
                  </p>
                  <p>
                    <strong>Model tensor shape:</strong>{' '}
                    {Array.isArray(caseData.preprocessing.model_input_shape)
                      ? caseData.preprocessing.model_input_shape.join(' × ')
                      : 'Not recorded'}
                  </p>
                  {caseData.preprocessing.not_applied?.length > 0 && (
                    <p>
                      <strong>Not applied:</strong>{' '}
                      {caseData.preprocessing.not_applied.join(', ')}
                    </p>
                  )}
                </div>
              </>
            ) : (
              <p className="text-sm text-slate-500">
                This saved analysis has no persisted preprocessing artifacts.
                No missing stages are reconstructed or assumed.
              </p>
            )}
          </section>

          {/* ORIGINAL IMAGE AND MODEL OUTPUTS */}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ImagePanel
              title="Original Coronary Angiogram"
              icon={FileImage}
              src={originalImageUrl}
              alt="Original X-ray coronary angiogram"
              description="Original uploaded X-ray coronary angiography image."
            />

            {syntaxMaskUrl && (
              <ImagePanel
                title="Syntax U-Net Artery Segmentation"
                icon={Bot}
                src={syntaxMaskUrl}
                alt="Syntax U-Net artery segmentation mask"
                description="Predicted artery foreground mask from the Syntax U-Net pipeline."
              />
            )}

            {stenosisMaskUrl && (
              <ImagePanel
                title="Attention U-Net V4 Stenosis Mask"
                icon={Target}
                src={stenosisMaskUrl}
                alt="Stenosis segmentation mask"
                description="Predicted stenosis-related mask from the Attention U-Net V4 pipeline."
              />
            )}

            {probabilityMapUrl && (
              <ImagePanel
                title="Stenosis Probability Map"
                icon={Activity}
                src={probabilityMapUrl}
                alt="Stenosis probability map"
                description="Model probability map. It is not a calibrated clinical confidence score."
              />
            )}

            {localizedImageUrl && (
              <ImagePanel
                title="Stenosis Candidate Localization"
                icon={MapPin}
                src={localizedImageUrl}
                alt="Localized stenosis candidates"
                description="Backend-generated localization visualization for extracted candidates."
              />
            )}
          </div>

          {/* CANDIDATE EXTRACTION */}

          {segmentation.candidateExtraction && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-3">
              <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                <Target className="w-5 h-5 text-rose-600" />
                Stenosis Candidate Extraction
              </h3>

              <p className="text-xs text-slate-500">
                Candidate regions from the Attention U-Net V4 mask. Model
                probabilities are not calibrated clinical confidence scores.
              </p>

              {Array.isArray(
                segmentation.candidateExtraction.candidates
              ) &&
              segmentation.candidateExtraction.candidates.length > 0 ? (
                <div className="overflow-x-auto border rounded-lg">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 text-slate-600">
                      <tr>
                        <th className="p-3">Candidate</th>
                        <th className="p-3">Bounding Box (x, y, w, h)</th>
                        <th className="p-3">Centroid (x, y)</th>
                        <th className="p-3">Area (pixels)</th>
                        <th className="p-3">Mean Probability</th>
                        <th className="p-3">Maximum Probability</th>
                      </tr>
                    </thead>
                    <tbody>
                      {segmentation.candidateExtraction.candidates.map(
                        (candidate, index) => (
                          <tr
                            key={candidate.candidate_id ?? index}
                            className="border-t"
                          >
                            <td className="p-3">
                              {candidate.candidate_id ?? index + 1}
                            </td>
                            <td className="p-3 font-mono">
                              {candidate.bounding_box
                                ? `${candidate.bounding_box.x}, ${candidate.bounding_box.y}, ${candidate.bounding_box.width}, ${candidate.bounding_box.height}`
                                : '—'}
                            </td>
                            <td className="p-3 font-mono">
                              {candidate.centroid
                                ? `${candidate.centroid.x}, ${candidate.centroid.y}`
                                : '—'}
                            </td>
                            <td className="p-3">
                              {candidate.area_pixels ?? '—'}
                            </td>
                            <td className="p-3">
                              {candidate.mean_probability ?? '—'}
                            </td>
                            <td className="p-3">
                              {candidate.maximum_probability ?? '—'}
                            </td>
                          </tr>
                        )
                      )}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-sm text-slate-500">
                  No candidate regions were persisted for this analysis.
                </p>
              )}
            </div>
          )}

          {/* LOCALIZATION DETAILS */}

          {segmentation.localization && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-3">
              <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                <MapPin className="w-5 h-5 text-rose-600" />
                Localization Details
              </h3>

              <p className="text-sm text-slate-700">
                Candidates localized:{' '}
                {segmentation.localization.candidate_count ?? '—'}
              </p>

              {Array.isArray(
                segmentation.localization.results
              ) && (
                <div className="overflow-x-auto border rounded-lg">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50">
                      <tr>
                        <th className="p-3">Candidate</th>
                        <th className="p-3">
                          Localization output
                        </th>
                      </tr>
                    </thead>

                    <tbody>
                      {segmentation.localization.results.map(
                        (item, index) => (
                          <tr
                            key={item.candidate_id ?? index}
                            className="border-t"
                          >
                            <td className="p-3">
                              {item.candidate_id ?? index + 1}
                            </td>

                            <td className="p-3">
                              <pre className="whitespace-pre-wrap">
                                {JSON.stringify(item, null, 2)}
                              </pre>
                            </td>
                          </tr>
                        )
                      )}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* SEGMENTATION OVERLAY */}

          {originalImageUrl && (syntaxOverlayUrl || syntaxMaskUrl) && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
              <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                <Layers className="w-5 h-5 text-rose-600" />
                Artery Segmentation Overlay
              </h3>

              <div className="bg-black rounded-lg border p-3">
                <ProtectedArtifactImage
                  src={syntaxOverlayUrl || syntaxMaskUrl}
                  alt="Syntax U-Net artery segmentation overlay"
                  className="w-full max-w-[600px] aspect-square object-contain mx-auto"
                />
              </div>

              <p className="text-xs text-slate-500">
                Red highlights predicted artery foreground regions over the original angiogram.
              </p>
            </div>
          )}

          {/* GEOMETRY MODEL SELECTION */}

          {isCombined && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
              <h3 className="text-sm font-semibold text-slate-900 mb-3">
                Geometry Analysis Model
              </h3>

              <div className="flex flex-wrap gap-2">
                {modelTypes.map((type) => (
                  <button
                    key={type}
                    type="button"
                    onClick={() => setActiveModel(type)}
                    className={`rounded-lg px-4 py-2 text-sm font-semibold border ${
                      activeModel === type
                        ? 'bg-blue-600 border-blue-600 text-white'
                        : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    {MODEL_LABELS[type]}
                  </button>
                ))}
              </div>

              <p className="text-xs text-slate-500 mt-2">
                Select a model to run its post-processing and centerline
                extraction. Experimental branch-wise narrowing estimation
                is calculated separately using the cleaned Syntax U-Net
                vessel geometry mask only.
              </p>
            </div>
          )}

          {/* POST-PROCESSING */}

          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                  <WandSparkles className="w-5 h-5 text-purple-600" />
                  Segmentation Post-processing
                </h3>

                <p className="text-xs text-slate-500 mt-1">
                  Morphological closing and small-component filtering for{' '}
                  {MODEL_LABELS[activeModel]}.
                </p>
              </div>

              <button
                type="button"
                onClick={() => runPostprocessing(activeModel)}
                disabled={Boolean(
                  loadingAction[`${activeModel}-postprocessing`]
                )}
                className="flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:bg-blue-300 text-white text-sm font-semibold px-4 py-2.5"
              >
                {loadingAction[`${activeModel}-postprocessing`] ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    Processing...
                  </>
                ) : (
                  <>
                    <WandSparkles className="w-4 h-4" />
                    Run Post-processing
                  </>
                )}
              </button>
            </div>

            <ErrorMessage
              message={
                actionErrors[`${activeModel}-postprocessing`]
              }
            />

            {postprocessData && (
              <div className="space-y-4">
                <p className="text-sm font-semibold text-emerald-700 flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4" />
                  Post-processing completed for{' '}
                  {MODEL_LABELS[activeModel]}.
                </p>

                <ImagePanel
                  title="Post-processed Segmentation Mask"
                  icon={Layers}
                  src={cleanedMaskUrl}
                  alt="Post-processed segmentation mask"
                  description="Mask after morphological closing and component filtering."
                />

                <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                  <MetricCard
                    label="Components"
                    value={postprocessStats?.component_count}
                  />

                  <MetricCard
                    label="Cleaned Pixels"
                    value={postprocessStats?.cleaned_foreground_pixels}
                  />

                  <MetricCard
                    label="Removed Pixels"
                    value={postprocessStats?.removed_pixels}
                  />

                  <MetricCard
                    label="Original Pixels"
                    value={postprocessStats?.original_foreground_pixels}
                  />
                </div>

                {postprocessStats?.components?.length > 0 && (
                  <div className="overflow-x-auto border border-slate-200 rounded-lg">
                    <table className="w-full text-xs text-left">
                      <thead className="bg-slate-50 text-slate-600">
                        <tr>
                          <th className="p-3">Component</th>
                          <th className="p-3">Area (pixels)</th>
                          <th className="p-3">Bounding Box</th>
                          <th className="p-3">Centroid</th>
                        </tr>
                      </thead>

                      <tbody>
                        {postprocessStats.components.map(
                          (component, index) => (
                            <tr
                              key={
                                component.component_id ?? index
                              }
                              className="border-t border-slate-100"
                            >
                              <td className="p-3">
                                {component.component_id ?? index + 1}
                              </td>

                              <td className="p-3">
                                {component.area_pixels ?? '—'}
                              </td>

                              <td className="p-3 font-mono">
                                {component.bounding_box
                                  ? `${component.bounding_box.x}, ${component.bounding_box.y}, ${component.bounding_box.width} × ${component.bounding_box.height}`
                                  : '—'}
                              </td>

                              <td className="p-3 font-mono">
                                {component.centroid
                                  ? `${component.centroid.x}, ${component.centroid.y}`
                                  : '—'}
                              </td>
                            </tr>
                          )
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* CENTERLINE EXTRACTION */}

          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                  <GitBranch className="w-5 h-5 text-indigo-600" />
                  Centerline Extraction
                </h3>

                <p className="text-xs text-slate-500 mt-1">
                    {activeModel === 'stenosis'
                      ? 'Attention U-Net V4 marks candidate regions. Vessel centerline and diameter outputs use the Syntax U-Net artery mask when it is available.'
                      : 'Run post-processing first. Centerline and diameter outputs are pixel-based estimates.'}
                </p>
              </div>

              <button
                type="button"
                onClick={() => runCenterline(activeModel)}
                disabled={Boolean(
                  loadingAction[`${activeModel}-centerline`]
                )}
                className="flex items-center gap-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:bg-indigo-300 text-white text-sm font-semibold px-4 py-2.5"
              >
                {loadingAction[`${activeModel}-centerline`] ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    Extracting...
                  </>
                ) : (
                  <>
                    <GitBranch className="w-4 h-4" />
                    Extract Centerline
                  </>
                )}
              </button>
            </div>

            <ErrorMessage
              message={
                actionErrors[`${activeModel}-centerline`]
              }
            />
            <ErrorMessage
              message={currentGeometry?.geometry_unavailable_reason}
            />

            {centerlineData && (
              <div className="space-y-4">
                <p className="text-sm font-semibold text-emerald-700 flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4" />
                  Centerline extraction completed for{' '}
                  {centerlineData.source_model ||
                    MODEL_LABELS[activeModel]}.
                </p>

                <p className="text-xs text-slate-600">
                  Centerline source:{' '}
                  <strong>
                    {centerlineData.source_model ||
                      MODEL_LABELS[activeModel]}
                  </strong>
                </p>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <ImagePanel
                    title={
                      centerlineOverlayUrl
                        ? 'Centerline over Original Image'
                        : 'Extracted Centerline Mask'
                    }
                    icon={GitBranch}
                    src={centerlineOverlayUrl || centerlineImageUrl}
                    alt="Extracted vessel centerline"
                    description="Skeleton extracted from the persisted cleaned vessel mask."
                  />
                  {centerlineMaskOverlayUrl && (
                    <ImagePanel
                      title="Centerline over Cleaned Vessel Mask"
                      icon={GitBranch}
                      src={centerlineMaskOverlayUrl}
                      alt="Vessel centerline over the cleaned vessel mask"
                      description="The centerline is overlaid on the exact cleaned mask used for geometry."
                    />
                  )}
                </div>

                <div className="grid grid-cols-2 lg:grid-cols-3 gap-3">
                  <MetricCard
                    label="Centerline Pixels"
                    value={centerlineStats?.centerline_pixel_count}
                  />

                  <MetricCard
                    label="Endpoints"
                    value={centerlineStats?.endpoint_count}
                  />

                  <MetricCard
                    label="Junctions"
                    value={centerlineStats?.junction_count}
                  />

                  <MetricCard
                    label="Mean Diameter"
                    value={
                      diameterStats?.mean_diameter_pixels !== undefined
                        ? formatNumber(
                            diameterStats.mean_diameter_pixels
                          )
                        : null
                    }
                    suffix=" px"
                  />

                  <MetricCard
                    label="Minimum Diameter"
                    value={
                      diameterStats?.minimum_diameter_pixels !== undefined
                        ? formatNumber(
                            diameterStats.minimum_diameter_pixels
                          )
                        : null
                    }
                    suffix=" px"
                  />

                  <MetricCard
                    label="Maximum Diameter"
                    value={
                      diameterStats?.maximum_diameter_pixels !== undefined
                        ? formatNumber(
                            diameterStats.maximum_diameter_pixels
                          )
                        : null
                    }
                    suffix=" px"
                  />
                </div>

                <p className="text-xs text-amber-700 bg-amber-50 border border-amber-100 rounded-lg p-3">
                  Diameter values are approximate pixel-based estimates from the segmentation mask. They are not calibrated clinical measurements or a diagnosis.
                </p>
              </div>
            )}
          </div>

          {/* STENOSIS PERCENTAGE ESTIMATION */}

          {(modelTypes.includes('syntax') ||
            Boolean(geometry.stenosis?.stenosisReport)) && (
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">
                    Experimental Stenosis Percentage Estimation
                  </h3>

                  <p className="text-xs text-slate-500 mt-1">
                    Uses the cleaned Syntax U-Net vessel mask, extracted
                    centerline, and branch-wise pixel diameter profiles.
                    This is an experimental geometry-based estimate,
                    not a clinically validated measurement.
                  </p>
                </div>

                <button
                  type="button"
                  onClick={runStenosisReport}
                  disabled={
                    !geometry.syntax.postprocessing ||
                    Boolean(
                      loadingAction['syntax-stenosis-report']
                    )
                  }
                  className="rounded-lg bg-rose-600 hover:bg-rose-700 disabled:bg-slate-300 text-white text-sm font-semibold px-4 py-2.5"
                >
                  {loadingAction['syntax-stenosis-report']
                    ? 'Calculating...'
                    : 'Estimate Narrowing'}
                </button>
              </div>

              {!geometry.syntax.postprocessing && (
                <p className="text-xs text-slate-500">
                  Run Syntax U-Net post-processing before estimating narrowing.
                </p>
              )}

              <ErrorMessage
                message={actionErrors['syntax-stenosis-report']}
              />

              {stenosisReport && (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <p className="text-xs text-slate-600">
                      Geometry source:{' '}
                      <strong>
                        {stenosisReport.geometry_mask_model || 'Syntax U-Net'}
                      </strong>
                    </p>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          downloadStenosisJson(stenosisReport, imageId)
                        }
                        className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 hover:bg-blue-100 text-blue-700 text-xs font-semibold px-3 py-2"
                      >
                        <Download className="w-3.5 h-3.5" />
                        Download JSON
                      </button>

                      <button
                        type="button"
                        onClick={() =>
                          downloadStenosisCsv(stenosisReport, imageId)
                        }
                        disabled={
                          !Array.isArray(stenosisReport.results) ||
                          stenosisReport.results.length === 0
                        }
                        className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-300 text-white text-xs font-semibold px-3 py-2"
                      >
                        <Download className="w-3.5 h-3.5" />
                        Download CSV
                      </button>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                    <MetricCard
                      label="Branches Extracted"
                      value={stenosisReport.branches_extracted}
                    />

                    <MetricCard
                      label="Branches Evaluated"
                      value={stenosisReport.branches_evaluated}
                    />

                    <MetricCard
                      label="Measurement Unit"
                      value={
                        stenosisReport.measurement_unit || 'pixels'
                      }
                    />
                  </div>

                  {Array.isArray(stenosisReport.results) && (
                    <div className="space-y-3">
                      {stenosisReport.results.map(
                        (branch, index) => (
                          <div
                            key={branch.branch_id ?? index}
                            className="border rounded-lg p-3"
                          >
                            <p className="text-sm font-semibold">
                              Branch {branch.branch_id ?? index + 1}
                            </p>

                            <pre className="mt-2 text-xs whitespace-pre-wrap overflow-auto">
                              {JSON.stringify(branch, null, 2)}
                            </pre>
                          </div>
                        )
                      )}
                    </div>
                  )}

                  <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">
                    {stenosisReport.notice ||
                      'Experimental pixel-based estimate only. This output is not clinically validated and must not be used as a diagnosis.'}
                  </p>
                </div>
              )}
            </div>
          )}

          {/* GRAD-CAM EXPLAINABILITY */}

          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-3">
            <h3 className="text-sm font-semibold text-slate-900">
              Explainable AI (Grad-CAM)
            </h3>

            <p className="text-xs text-slate-500">
              Select the same angiography image used for this case. The Grad-CAM API accepts an uploaded image file.
            </p>

            <div className="flex flex-wrap items-center gap-3">
              <input
                type="file"
                accept=".png,.jpg,.jpeg,image/png,image/jpeg"
                onChange={(event) => {
                  setGradCamFile(
                    event.target.files?.[0] || null
                  );
                  setGradCamError('');
                  setGradCamData(null);
                }}
                className="block max-w-full text-sm text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-slate-700"
              />

              <button
                type="button"
                onClick={runGradCam}
                disabled={gradCamLoading || !gradCamFile}
                className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold text-white hover:bg-violet-700 disabled:bg-slate-300"
              >
                {gradCamLoading
                  ? 'Generating...'
                  : 'Generate Grad-CAM'}
              </button>
            </div>

            <ErrorMessage message={gradCamError} />

            {gradCamData && (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <ImagePanel
                  title="Grad-CAM Heatmap"
                  src={makeBackendUrl(gradCamData.heatmap_url)}
                  alt="Grad-CAM heatmap"
                />

                <ImagePanel
                  title="Grad-CAM Overlay"
                  src={makeBackendUrl(gradCamData.overlay_url)}
                  alt="Grad-CAM overlay"
                />
              </div>
            )}

            {gradCamData && (
              <div className="rounded-lg bg-slate-50 border p-3 text-xs text-slate-600 space-y-1">
                <p>
                  <strong>Method:</strong>{' '}
                  {gradCamData.method || '—'}
                </p>

                <p>
                  <strong>Target Layer:</strong>{' '}
                  {gradCamData.target_layer || '—'}
                </p>

                <p>
                  <strong>Experimental:</strong>{' '}
                  {gradCamData.experimental ? 'Yes' : 'Not specified'}
                </p>
              </div>
            )}
          </div>
        </>
      ) : selectedAnalysisLoading && !selectedAnalysisResult ? null : (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-10 text-center">
          <FileImage className="w-10 h-10 mx-auto text-slate-400 mb-3" />

          <h3 className="text-base font-semibold text-slate-800">
            {selectedAnalysisError
              ? 'Saved analysis could not be loaded'
              : selectedAnalysisSummary?.analysis_status?.toLowerCase() ===
                  'failed'
                ? 'Saved analysis failed'
                : selectedAnalysisId
                  ? 'No segmentation output saved for this analysis'
                  : 'No segmentation results yet'}
          </h3>

          <p className="text-sm text-slate-500 mt-1">
            {selectedAnalysisError
              ? selectedAnalysisError
              : selectedAnalysisId
                ? 'This saved analysis has no persisted segmentation artifacts. It will not be rerun automatically.'
                : 'Upload an X-ray coronary angiography image to start the analysis workflow.'}
          </p>

          <Button
            variant="primary"
            size="sm"
            icon={UploadCloud}
            onClick={() =>
              navigate(`/upload?caseId=${caseData.id}`)
            }
          >
            Upload Scan
          </Button>
        </div>
      )}

      {/* UPLOADED FILE INFORMATION */}

      {hasUploadedFile && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">
            Uploaded File Information
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs text-slate-600">
            <p>
              <strong>File:</strong> {caseData.file.name}
            </p>

            <p>
              <strong>Size:</strong>{' '}
              {formatBytes(caseData.file.size)}
            </p>

            <p>
              <strong>Dimensions:</strong>{' '}
              {caseData.file.dimensions || 'Not recorded'}
            </p>

            <p>
              <strong>Uploaded:</strong>{' '}
              {formatDate(caseData.file.uploadedAt)}
            </p>
          </div>
        </div>
      )}

      {/* RESEARCH DISCLAIMER */}

      <p className="text-xs text-slate-500">
        Research-use notice: outputs are AI-assisted experimental results for X-ray coronary angiography. They are not a standalone clinical diagnosis or clinically validated measurements.
      </p>
    </div>
  );
}
