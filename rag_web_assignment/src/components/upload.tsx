import { Button, styled, CircularProgress, Alert } from "@mui/material";
import CloudUploadIcon from "@mui/icons-material/CloudUpload";
import { useState, type Dispatch } from "react";
import { uploadDocument } from "../services/chatApi";

const VisuallyHiddenInput = styled("input")({
  clip: "rect(0 0 0 0)",
  clipPath: "inset(50%)",
  height: 1,
  overflow: "hidden",
  position: "absolute",
  bottom: 0,
  left: 0,
  whiteSpace: "nowrap",
  width: 1,
});

export default function Upload({
  setFilename,
}: {
  setFilename: Dispatch<string | null>;
}) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    // Validate PDF format
    if (file.type !== "application/pdf") {
      setError("Only PDF files are supported. Please select a PDF file.");
      return;
    }

    setError(null);
    setIsUploading(true);

    try {
      // Upload the file to the API
      const response = await uploadDocument(file);

      if (response.success) {
        setSelectedFile(file);
        setFilename(file.name);
      } else {
        throw new Error("Upload failed");
      }
    } catch (err) {
      console.error("Upload error:", err);
      setError(
        err instanceof Error
          ? err.message
          : "Failed to upload document. Please try again."
      );
      setSelectedFile(null);
      setFilename(null);
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div style={{ textAlign: "center" }}>
      {error && (
        <Alert
          severity="error"
          onClose={() => setError(null)}
          sx={{ mb: 2, maxWidth: "500px", mx: "auto" }}
        >
          {error}
        </Alert>
      )}

      {selectedFile ? (
        <div style={{ marginBottom: "16px" }}>
          <p style={{ color: "#ffffffff", fontWeight: "500" }}>
            📄 {selectedFile.name}
          </p>
          <Button
            component="label"
            variant="outlined"
            size="small"
            sx={{ textTransform: "none" }}
            disabled={isUploading}
          >
            {isUploading ? (
              <>
                <CircularProgress size={16} sx={{ mr: 1 }} />
                Uploading...
              </>
            ) : (
              "Change file"
            )}
            <VisuallyHiddenInput
              type="file"
              accept=".pdf,application/pdf"
              onChange={handleFileChange}
            />
          </Button>
        </div>
      ) : (
        <div>
          <Button
            component="label"
            role={undefined}
            variant="contained"
            tabIndex={-1}
            disabled={isUploading}
            sx={{
              backgroundColor: "#f0f0f0",
              color: "#1f2937",
              textTransform: "none",
              padding: "12px 24px",
              borderRadius: "8px",
              border: "2px dashed #d1d5db",
              cursor: "pointer",
              transition: "all 0.2s",
              "&:hover": {
                backgroundColor: "#e5e7eb",
                borderColor: "#9ca3af",
              },
              "&.Mui-disabled": {
                backgroundColor: "#e5e7eb",
                color: "#6b7280",
              },
            }}
          >
            {isUploading ? (
              <>
                <CircularProgress size={20} sx={{ mr: 1 }} />
                Uploading...
              </>
            ) : (
              <>
                <CloudUploadIcon sx={{ mr: 1 }} />
                Click to upload PDF
              </>
            )}
            <VisuallyHiddenInput
              type="file"
              accept=".pdf,application/pdf"
              onChange={handleFileChange}
            />
          </Button>
          <p style={{ color: "#9ca3af", fontSize: "12px", marginTop: "8px" }}>
            Only PDF files are supported
          </p>
        </div>
      )}
    </div>
  );
}
