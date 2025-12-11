# PharmaScan Pipeline

## Overview

PharmaScan is a pharmaceutical document processing application that extracts structured data from scanned pharmacy order form images. The system uses AWS Textract for OCR (Optical Character Recognition) and applies advanced post-processing to achieve high-accuracy data extraction.

The application has two main components:
1. **Python Backend Pipeline** - Handles Textract post-processing, table reconstruction, fuzzy matching, and data validation
2. **TypeScript/React Web Application** - Provides a 4-step workflow UI for uploading images, processing OCR, reviewing/editing data, and exporting to XML/CSV

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend (React + TypeScript)
- **Framework**: React with TypeScript, built using Vite
- **Styling**: Tailwind CSS with shadcn/ui component library
- **State Management**: TanStack React Query for server state
- **Routing**: Wouter (lightweight router)
- **Design System**: Material Design principles adapted for medical/pharmaceutical context with Inter font family

### Backend (Express + TypeScript)
- **Runtime**: Node.js with Express
- **API Pattern**: RESTful endpoints under `/api/`
- **File Handling**: Multer for multipart form uploads (images stored in memory)
- **OCR Service**: AWS Textract via `@aws-sdk/client-textract`

### Python Processing Pipeline
- **Purpose**: Advanced post-processing of Textract results
- **Components**:
  - `TableBuilder` - Reconstructs table structure from Textract blocks using geometric analysis
  - `RowReconstructor` - Pattern matching to build complete records from extracted text
  - `CellCorrector` - Fuzzy matching using RapidFuzz against known dictionaries
  - `ValueNormalizer` - Standardizes all field values (dates, phones, names, etc.)
  - `FieldValidator` - Validates field types against expected patterns

### Data Flow
1. User uploads pharmaceutical form images via web UI
2. Express server receives images and sends to AWS Textract
3. Raw OCR text is returned to the frontend
4. Client-side parser extracts structured fields from OCR text
5. User reviews/edits parsed data in a table interface
6. Export to XML or CSV format

### Field Schema
The application processes 47 defined fields including customer info, addresses, medical details (blood group, allergies, etc.), billing info, and medication details (drug name, dosage, tablets, cost).

## External Dependencies

### AWS Services
- **AWS Textract** - Core OCR engine for document text extraction
- Requires `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, and `AWS_REGION` environment variables

### Python Libraries
- `boto3` - AWS SDK for Python (Textract client)
- `pandas` - Data manipulation and CSV handling
- `rapidfuzz` - Fuzzy string matching for OCR error correction
- `python-dateutil` - Date parsing for multiple formats

### Node.js Packages
- `@aws-sdk/client-textract` - AWS Textract integration
- `express` - HTTP server framework
- `multer` - File upload handling
- `drizzle-orm` - ORM (database schema defined but not currently connected)

### Frontend Libraries
- `@tanstack/react-query` - Server state management
- `@radix-ui/*` - Accessible UI primitives
- `framer-motion` - Animations
- `wouter` - Client-side routing
- `zod` - Schema validation