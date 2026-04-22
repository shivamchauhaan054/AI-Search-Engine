import React, { useState } from 'react';
import { useAuth, useUser } from '@clerk/clerk-react';
import { apiService } from '../../services/api.service';
import { useNavigate } from 'react-router-dom';
import { Upload, FileText, CheckCircle, AlertCircle, Loader } from 'lucide-react';

export default function UploadDataset({ setCurrentPage }) {
    const { getToken } = useAuth();
    const { user } = useUser();
    const navigate = useNavigate();
    const [file, setFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [error, setError] = useState(null);

    const handleFileChange = (e) => {
        if (e.target.files && e.target.files[0]) {
            setFile(e.target.files[0]);
            setError(null);
        }
    };

    const handleUpload = async (e) => {
        e.preventDefault();
        if (!file) {
            setError("Please select a file first.");
            return;
        }

        setUploading(true);
        setError(null);

        try {
            // Upload dataset directly to /products/upload endpoint
            // This endpoint automatically:
            // 1. Uses the authenticated user's ID as merchant_id (multi-tenant isolation)
            // 2. Processes the CSV/Excel file
            // 3. Saves products to MongoDB with user isolation
            // 4. Generates embeddings and stores in Pinecone with user namespace
            const response = await apiService.products.upload(file);
            
            console.log("Upload successful:", response);
            
            // Navigate to Assistant page to use the AI shopping assistant
            if (setCurrentPage) {
                setCurrentPage('assistant');
            } else {
                navigate('/assistant');
            }

        } catch (err) {
            console.error("Upload error:", err);
            setError(err.message || "Upload failed. Please check your file format and try again.");
        } finally {
            setUploading(false);
        }
    };

    return (
        <div className="min-h-screen bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
            <div className="max-w-md w-full mx-auto space-y-8">
                <div>
                    <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">
                        Upload Your Product Dataset
                    </h2>
                    <p className="mt-2 text-center text-sm text-gray-600">
                        Upload a CSV file to create your personalized AI Shopping Assistant.
                    </p>
                </div>

                <div className="bg-white py-8 px-4 shadow sm:rounded-lg sm:px-10">
                    <form className="space-y-6" onSubmit={handleUpload}>

                        <div className="flex justify-center px-6 pt-5 pb-6 border-2 border-gray-300 border-dashed rounded-md">
                            <div className="space-y-1 text-center">
                                <Upload className="mx-auto h-12 w-12 text-gray-400" />
                                <div className="flex text-sm text-gray-600">
                                    <label htmlFor="file-upload" className="relative cursor-pointer bg-white rounded-md font-medium text-indigo-600 hover:text-indigo-500 focus-within:outline-none focus-within:ring-2 focus-within:ring-offset-2 focus-within:ring-indigo-500">
                                        <span>Upload a file</span>
                                    </label>
                                    <p className="pl-1">or drag and drop</p>
                                </div>
                                <p className="text-xs text-gray-500">
                                    CSV or Excel files up to 10MB
                                </p>
                                <input id="file-upload" name="file-upload" type="file" className="sr-only" accept=".csv,.xlsx,.xls" onChange={handleFileChange} />
                            </div>
                        </div>

                        {file && (
                            <div className="flex items-center space-x-2 text-sm text-gray-700 bg-gray-50 p-2 rounded">
                                <FileText className="h-5 w-5 text-blue-500" />
                                <span>{file.name}</span>
                            </div>
                        )}

                        {error && (
                            <div className="flex items-center space-x-2 text-sm text-red-600 bg-red-50 p-2 rounded">
                                <AlertCircle className="h-5 w-5" />
                                <span>{error}</span>
                            </div>
                        )}

                        <div>
                            <button
                                type="submit"
                                disabled={uploading || !file}
                                className={`w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white ${uploading ? 'bg-indigo-400' : 'bg-indigo-600 hover:bg-indigo-700'} focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500`}
                            >
                                {uploading ? (
                                    <span className="flex items-center">
                                        <Loader className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" />
                                        Uploading & Processing...
                                    </span>
                                ) : (
                                    "Create AI Assistant"
                                )}
                            </button>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    );
}
