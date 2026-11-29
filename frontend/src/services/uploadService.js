import { apiClient } from './api';
import { caseService } from './caseService';

function validateCaseId(caseId) {
  const numericId = Number(caseId);
  if (!Number.isInteger(numericId) || numericId <= 0) {
    throw new Error('Please select a valid research case.');
  }
  return numericId;
}

export const uploadService = {
  async uploadScan(caseId, file, onProgress = () => {}, modelType = 'syntax') {
    const numericCaseId = validateCaseId(caseId);
    if (!file) {
      throw new Error('Please select an angiography image.');
    }
    if (!['syntax', 'stenosis', 'combined'].includes(modelType)) {
      throw new Error('Invalid segmentation model selected.');
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
      onProgress(5);
      const uploadResponse = await apiClient.post(
        `/sql/cases/${numericCaseId}/images`,
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (event) => {
            if (event.total) {
              onProgress(
                Math.min(Math.round((event.loaded / event.total) * 55), 55)
              );
            }
          },
          timeout: 120000,
        }
      );

      const imageId = uploadResponse.data?.image_id;
      if (!Number.isInteger(imageId) || imageId <= 0) {
        throw new Error('The local API did not return a valid image ID.');
      }

      onProgress(65);
      const response = await apiClient.post(
        `/sql/cases/${numericCaseId}/analyses`,
        null,
        {
          params: { image_id: imageId, model_type: modelType },
          timeout: 600000,
        }
      );
      const result = response.data;
      if (
        result?.analysis_status !== 'completed' ||
        result?.success !== true ||
        !result?.caseSegmentation
      ) {
        throw new Error(
          'The local API did not confirm a completed, persisted analysis.'
        );
      }

      onProgress(100);
      return result;
    } catch (error) {
      throw new Error(
        error.message || 'Image upload and local analysis failed.'
      );
    }
  },

  async getPreprocessingStatus(caseId) {
    const targetCase = await caseService.getCaseById(caseId);
    const analysis = targetCase.latestAnalysis;
    return {
      caseId: targetCase.id,
      stage: analysis?.analysis_status === 'completed'
        ? 'PREPROCESSING_COMPLETED'
        : targetCase.file
          ? 'AWAITING_PREPROCESSING'
          : 'NOT_UPLOADED',
      lastUpdated: analysis?.completed_at || targetCase.createdAt,
      filePresent: Boolean(targetCase.file),
    };
  },

  async getSegmentationResults(caseId) {
    const analyses = await caseService.getCaseAnalyses(caseId);
    const completed = analyses.find(
      (analysis) =>
        analysis.analysis_status === 'completed' && analysis.result
    );
    if (!completed) {
      return {
        isAvailable: false,
        message: 'No completed analysis is available for this case.',
        caseId,
      };
    }

    return {
      isAvailable: true,
      caseId,
      analysisId: completed.analysis_id,
      ...completed.result.caseSegmentation,
    };
  },
};
