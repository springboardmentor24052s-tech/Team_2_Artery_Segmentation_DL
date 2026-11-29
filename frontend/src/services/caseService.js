import { apiClient } from './api';
import { CASE_STATUS } from '../utils/constants';

function mapBackendStatus(status) {
  const normalized = String(status || 'pending')
    .toLowerCase()
    .replace(/[\s_]+/g, '');

  if (normalized === 'completed') return CASE_STATUS.COMPLETED;
  if (normalized === 'processing') return CASE_STATUS.PROCESSING;
  if (normalized === 'uploaded') return CASE_STATUS.UPLOADED;
  if (normalized === 'failed') return CASE_STATUS.FAILED;
  if (normalized === 'awaitingupload') return CASE_STATUS.AWAITING_UPLOAD;
  return CASE_STATUS.CREATED;
}

function mapBackendCase(caseRecord) {
  if (!caseRecord) return null;
  const latestResult = caseRecord.latest_analysis?.result;

  return {
    id: String(caseRecord.case_id),
    numericId: caseRecord.case_id,
    name: caseRecord.case_name,
    description: caseRecord.description || '',
    notes: caseRecord.notes || '',
    targetRegion: caseRecord.target_vessel || 'Unspecified',
    imageType: '2D XCA Frame',
    imageModality:
      caseRecord.imaging_modality ||
      'X-ray Coronary Angiography (2D XCA Frame)',
    createdAt: caseRecord.created_at,
    status: mapBackendStatus(caseRecord.status),
    preprocessingStage: latestResult
      ? 'PREPROCESSING_COMPLETED'
      : 'NOT_UPLOADED',
    file: latestResult?.file || null,
    preprocessing: latestResult?.preprocessing || null,
    segmentation:
      latestResult?.caseSegmentation || latestResult?.segmentation || null,
    geometryResults: latestResult?.geometryResults || null,
    latestAnalysis: caseRecord.latest_analysis || null,
    isSynthetic: false,
  };
}

function mapFrontendStatus(status) {
  const normalized = String(status || CASE_STATUS.CREATED)
    .toLowerCase()
    .replace(/[\s_]+/g, '');

  if (normalized === 'completed') return 'completed';
  if (normalized === 'processing') return 'processing';
  if (normalized === 'uploaded') return 'uploaded';
  if (normalized === 'failed') return 'failed';
  if (normalized === 'awaitingupload') return 'awaiting_upload';
  return 'pending';
}

function validateId(id, label) {
  const numericId = Number(id);
  if (!Number.isInteger(numericId) || numericId <= 0) {
    throw new Error(`Invalid ${label} identifier: "${id}".`);
  }
  return numericId;
}

export const caseService = {
  async getCases(filters = {}) {
    const response = await apiClient.get('/sql/cases');
    let cases = (response.data || []).map(mapBackendCase);

    if (filters.search) {
      const query = filters.search.toLowerCase().trim();
      cases = cases.filter(
        (researchCase) =>
          researchCase.id.toLowerCase().includes(query) ||
          researchCase.name.toLowerCase().includes(query) ||
          researchCase.targetRegion?.toLowerCase().includes(query)
      );
    }

    if (filters.status && filters.status !== 'All') {
      cases = cases.filter((researchCase) => researchCase.status === filters.status);
    }
    return cases;
  },

  async getCaseById(id) {
    const numericId = validateId(id, 'case');
    const response = await apiClient.get(`/sql/cases/${numericId}`);
    return mapBackendCase(response.data);
  },

  async createCase(caseData) {
    const payload = {
      case_name: caseData.name.trim(),
      imaging_modality:
        caseData.imageModality ||
        'X-ray Coronary Angiography (2D XCA Frame)',
      target_vessel:
        caseData.targetRegion || 'Full Coronary Tree (Unspecified)',
      description: caseData.description || null,
      notes: caseData.notes || null,
      status: 'pending',
    };
    const response = await apiClient.post('/sql/cases', payload);
    return mapBackendCase(response.data);
  },

  async updateCase(id, updates) {
    const numericId = validateId(id, 'case');
    const supportedFields = new Set([
      'name',
      'imageModality',
      'targetRegion',
      'status',
      'description',
      'notes',
    ]);
    const unsupportedFields = Object.keys(updates).filter(
      (field) => !supportedFields.has(field)
    );
    if (unsupportedFields.length > 0) {
      throw new Error(
        `The local case API does not support persisting: ${unsupportedFields.join(', ')}.`
      );
    }

    const payload = {};
    if (updates.name !== undefined) payload.case_name = updates.name;
    if (updates.imageModality !== undefined) {
      payload.imaging_modality = updates.imageModality;
    }
    if (updates.targetRegion !== undefined) {
      payload.target_vessel = updates.targetRegion;
    }
    if (updates.status !== undefined) {
      payload.status = mapFrontendStatus(updates.status);
    }
    if (updates.description !== undefined) {
      payload.description = updates.description;
    }
    if (updates.notes !== undefined) payload.notes = updates.notes;
    if (Object.keys(payload).length === 0) {
      throw new Error('No supported case fields were provided for update.');
    }

    const response = await apiClient.patch(`/sql/cases/${numericId}`, payload);
    return mapBackendCase(response.data);
  },

  async deleteCase(id) {
    const numericId = validateId(id, 'case');
    await apiClient.delete(`/sql/cases/${numericId}`);
  },

  async getCaseAnalyses(caseId) {
    const numericId = validateId(caseId, 'case');
    const response = await apiClient.get(
      `/sql/cases/${numericId}/analyses`
    );
    return response.data || [];
  },

  async getCaseAnalysis(caseId, analysisId) {
    const numericCaseId = validateId(caseId, 'case');
    const numericAnalysisId = validateId(analysisId, 'analysis');
    const response = await apiClient.get(
      `/sql/cases/${numericCaseId}/analyses/${numericAnalysisId}`
    );
    return response.data;
  },

  async downloadAnalysisReport(caseId, analysisId) {
    const numericCaseId = validateId(caseId, 'case');
    const numericAnalysisId = validateId(analysisId, 'analysis');

    try {
      const response = await apiClient.get(
        `/sql/cases/${numericCaseId}/analyses/${numericAnalysisId}/report.pdf`,
        {
          responseType: 'blob',
          headers: { Accept: 'application/pdf' },
        }
      );
      if (!response.data?.size || response.headers['content-type'] !== 'application/pdf') {
        throw new Error('The backend did not return a valid PDF report.');
      }

      const url = URL.createObjectURL(response.data);
      const link = document.createElement('a');
      link.href = url;
      link.download =
        `arteryai_case_${numericCaseId}_analysis_${numericAnalysisId}_report.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) {
      if (error.data instanceof Blob) {
        let payload = null;
        try {
          payload = JSON.parse(await error.data.text());
        } catch {
          payload = null;
        }
        if (typeof payload?.detail === 'string') {
          throw new Error(payload.detail);
        }
      }
      throw new Error(error.message || 'The PDF report could not be downloaded.');
    }
  },

  async runGeometryAction(caseId, analysisId, operation, modelType) {
    const numericCaseId = validateId(caseId, 'case');
    const numericAnalysisId = validateId(analysisId, 'analysis');
    const response = await apiClient.post(
      `/sql/cases/${numericCaseId}/analyses/${numericAnalysisId}/geometry/${operation}`,
      null,
      { params: { model_type: modelType } }
    );
    return response.data;
  },

  async generateGradCam(caseId, analysisId, file) {
    const numericCaseId = validateId(caseId, 'case');
    const numericAnalysisId = validateId(analysisId, 'analysis');
    if (!file) {
      throw new Error('Select the original scan for Grad-CAM.');
    }

    const formData = new FormData();
    formData.append('file', file);
    const response = await apiClient.post(
      `/sql/cases/${numericCaseId}/analyses/${numericAnalysisId}/explainability/gradcam`,
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 600000,
      }
    );
    return response.data;
  },
};
