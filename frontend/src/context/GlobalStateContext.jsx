import React, { createContext, useContext, useState } from 'react';

const GlobalStateContext = createContext();

export const GlobalStateProvider = ({ children }) => {
    /* Upload State (Lifted for persistence across pages) */
    const [uploadState, setUploadState] = useState({
        file: null,
        parsedData: null,
        columns: [],
        error: null,
        uploadStatus: null, // 'uploading', 'processing', 'success', 'error'
        mapping: {},
        dragActive: false
    });

    const updateUploadState = (updates) => {
        setUploadState(prev => ({ ...prev, ...updates }));
    };

    return (
        <GlobalStateContext.Provider value={{ uploadState, updateUploadState }}>
            {children}
        </GlobalStateContext.Provider>
    );
};

export const useGlobalState = () => useContext(GlobalStateContext);
