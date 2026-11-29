ArteryAI – Frontend

1. Project Overview

ArteryAI is the frontend application for Artery Segmentation and Stenosis Detection Using Advanced Deep Learning Techniques. It provides a user-friendly interface for uploading angiography images, managing cases, viewing processing status, and visualizing segmentation results when available.

The frontend is designed to integrate with a backend API that handles image processing and deep learning model inference.

2. Features

- Dashboard: Displays an overview of cases and project activity.
- Case Management: View and organize patient imaging cases using the available case information.
- Image Upload: Provides an interface for selecting angiography images for processing.
- Processing Status: Displays the available status of image-processing tasks.
- Segmentation Results: Provides a UI for viewing segmentation outputs when available.
- A mock-case data module and mock-mode flag exist in the source, but the
  current API service flow does not consume them.
- Responsive UI: Designed to work across different screen sizes.
- Reusable Components: Uses reusable UI components to maintain consistency across pages.

3. Technology Stack

- React – Building the user interface
- Vite – Development server and build tool
- Tailwind CSS – Styling and responsive layouts
- React Router – Client-side navigation
- Axios – HTTP requests to backend APIs
- Lucide React – Icons
- JavaScript – Frontend programming language

4. Project Structure

frontend/
├── public/
├── src/
│ ├── components/ # Reusable UI components
│ ├── pages/ # Application pages
│ ├── services/ # API and application services
│ ├── contexts/ # Shared application state
│ ├── mocks/ # Sample data for demo mode
│ ├── App.jsx # Main application component
│ └── main.jsx # Application entry point
├── .env.example # Example environment configuration
├── index.html
├── package.json
├── vite.config.js
└── README.md

The structure above is illustrative. Keep only folders and files that exist in your project.

5. Prerequisites

Install the following before running the application:

- Node.js (a version compatible with the project dependencies)
- npm
- Git

6. Installation

Navigate to the frontend directory:

cd frontend

Install dependencies:

npm install

7. Environment Configuration

Create a local `.env.local` file based on `.env.example` when the example values
need to be changed.

Example configuration:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
VITE_BACKEND_URL=http://127.0.0.1:8000
VITE_USE_MOCK=false
VITE_SUPPORTED_IMAGE_FORMATS=.png,.jpg,.jpeg
VITE_MAX_UPLOAD_SIZE_MB=25
```

The backend signing secret must never be placed in frontend environment variables.

8. Run the Application

Start the Vite development server:

npm run dev

Open the local URL printed in your terminal, usually:

http://localhost:5173

9. Mock and Demo Mode

`VITE_USE_MOCK` is present as a configuration flag, but no current service
uses the exported mock-mode value and `mockCases.js` is not wired into the
active account/case/analysis flow. Keep it false. Local workflows use the
backend API, and the application does not substitute sample predictions when
a model or checkpoint is unavailable.

10. Backend Integration

The frontend communicates with the local FastAPI backend for authentication,
case management, image uploads, persisted analyses, and protected artifacts.
See the repository-root `README.md` for the local startup instructions.

11. Build the Application

To create a production build:

npm run build

To preview the production build locally, if the preview script is configured:

npm run preview

12. Development Notes

- Keep components reusable and maintain a consistent UI.
- Use responsive layouts and accessible form controls.
- Validate image file types and sizes before upload.
- Handle API errors and loading states clearly.
- Keep mock data separate from actual backend responses.
- Do not display mock segmentation results as real medical findings.
- Test changes before pushing them to the shared repository.

13. Project Status

The frontend is part of the local ArteryAI research/demo application. See the
repository-root `README.md` and `TESTING_AND_VALIDATION.md` for current
implementation status and verification evidence.

This frontend is intended for project development and demonstration. Its interface does not independently provide a clinically validated diagnosis.

⸻

Project: ArteryAI – Artery Segmentation and Stenosis Detection
Module: Frontend
Framework: React + Vite
Styling: Tailwind CSS
