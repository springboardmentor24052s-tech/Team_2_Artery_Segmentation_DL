
import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useMemo,
  useCallback,
} from 'react';

import { caseService } from '../services/caseService';
import { uploadService } from '../services/uploadService';
import { CASE_STATUS } from '../utils/constants';
import { useAuth } from './AuthContext';

const CaseContext = createContext(null);

export function CaseProvider({ children }) {
  const { isAuthenticated } = useAuth();
  const [cases, setCases] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchCases = useCallback(async (filters = {}) => {
    try {
      setIsLoading(true);
      setError(null);

      const data = await caseService.getCases(filters);
      setCases(data);
      return true;
    } catch (err) {
      setError(err.message || 'Failed to fetch research cases');
      return false;
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isAuthenticated) {
      fetchCases();
    }
  }, [fetchCases, isAuthenticated]);

  const createCase = async (caseData) => {
    const newCase = await caseService.createCase(caseData);

    setCases((prev) => [newCase, ...prev]);

    return newCase;
  };

  const updateCase = async (id, updates) => {
    const updated = await caseService.updateCase(id, updates);

    setCases((prev) =>
      prev.map((c) =>
        String(c.id) === String(id) ? { ...c, ...updated } : c
      )
    );

    return updated;
  };

  const deleteCase = async (id) => {
    await caseService.deleteCase(id);
    setCases((previous) =>
      previous.filter((researchCase) => String(researchCase.id) !== String(id))
    );
  };

  // Upload an angiography scan using the selected segmentation model.
  // modelType can be 'syntax' or 'stenosis'.
  const uploadCaseScan = async (
    caseId,
    file,
    onProgress,
    modelType = 'syntax'
  ) => {
    const result = await uploadService.uploadScan(
      caseId,
      file,
      onProgress,
      modelType
    );

    setCases((previous) =>
      previous.map((researchCase) =>
        String(researchCase.id) === String(caseId)
          ? {
              ...researchCase,
              status: result.caseStatus || researchCase.status,
              file: result.file,
              preprocessing: result.preprocessing,
              segmentation: result.caseSegmentation,
              geometryResults: result.geometryResults,
              latestAnalysis: {
                analysis_id: result.analysis_id,
                image_id: result.image_id,
                analysis_status: result.analysis_status,
                result: {
                  file: result.file,
                  preprocessing: result.preprocessing,
                  caseSegmentation: result.caseSegmentation,
                  geometryResults: result.geometryResults,
                },
              },
            }
          : researchCase
      )
    );

    return result;
  };

  const refreshCases = () => {
    return fetchCases();
  };

  // Derive statistics from cases returned by the authenticated API.
  const stats = useMemo(() => {
    const total = cases.length;

    const awaitingProcessing = cases.filter(
      (c) =>
        c.status === CASE_STATUS.CREATED ||
        c.status === CASE_STATUS.AWAITING_UPLOAD ||
        c.status === CASE_STATUS.UPLOADED
    ).length;

    const processing = cases.filter(
      (c) => c.status === CASE_STATUS.PROCESSING
    ).length;

    const completed = cases.filter(
      (c) => c.status === CASE_STATUS.COMPLETED
    ).length;

    const failed = cases.filter(
      (c) => c.status === CASE_STATUS.FAILED
    ).length;

    return {
      total,
      awaitingProcessing,
      processing,
      completed,
      failed,
    };
  }, [cases]);

  return (
    <CaseContext.Provider
      value={{
        cases,
        stats,
        isLoading,
        error,
        fetchCases,
        createCase,
        updateCase,
        deleteCase,
        uploadCaseScan,
        refreshCases,
      }}
    >
      {children}
    </CaseContext.Provider>
  );
}

export function useCases() {
  const context = useContext(CaseContext);

  if (!context) {
    throw new Error('useCases must be used within a CaseProvider');
  }

  return context;
}
