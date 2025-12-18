# Visual UI Comparison Tool

An AI-powered tool that uses Claude's Visual API to detect and highlight subtle UI changes between screenshots with pixel-perfect accuracy.

## Features

- **Direct Visual Comparison**: Analyzes both screenshots simultaneously in a single API call
- **Precise Bounding Boxes**: Claude provides tight, pixel-accurate bounding boxes around changed elements
- **Smart Change Detection**: Identifies only actual content changes, ignoring positional variations
- **Color-Coded Annotations**: Red (critical), orange (moderate), yellow (minor) impact indicators
- **Comprehensive Reports**: Detailed markdown reports with change analysis and UX impact assessment

## How It Works

1. **Single API Call**: Both images are sent together to Claude's vision model
2. **AI Analysis**: Claude compares images side-by-side and identifies exact content changes
3. **OCR Localization**: Tesseract OCR finds precise pixel coordinates for changed text
4. **Tight Bounding Boxes**: Creates boxes that wrap tightly around only the changed elements
5. **Visual Annotation**: Generates annotated images with color-coded highlights
6. **Impact Report**: Creates detailed markdown report with UX impact analysis

## Setup

1. Install Tesseract OCR (required for precise text detection):
```bash
# macOS
brew install tesseract

# Ubuntu/Debian
sudo apt-get install tesseract-ocr

# Windows
# Download from: https://github.com/UB-Mannheim/tesseract/wiki
```

2. Install Python dependencies:
```bash
pip3 install -r requirements.txt
```

3. Create a `.env` file with your Anthropic API key:
```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

4. Place your screenshots in the `images/` folder as:
   - `image1.png` (before version)
   - `image2.png` (after version)

## Usage

Run the analysis:
```bash
python3 analyze_ui_changes.py
```

The tool will:
1. Perform direct visual comparison using Claude API
2. Identify actual content changes (text, prices, styling, etc.)
3. Generate annotated images with tight bounding boxes
4. Create a comprehensive comparison report

## Output Files

- `output/image1_annotated.png` - Before screenshot with changes highlighted
- `output/image2_annotated.png` - After screenshot with changes highlighted
- `output/comparison_side_by_side.png` - Side-by-side comparison view
- `output/comparison_report.md` - Comprehensive analysis report

## Color Coding

- 🔴 **Red**: Critical changes (major functionality or user understanding impact)
- 🟠 **Orange**: Moderate changes (noticeable interaction changes)
- 🟡 **Yellow**: Minor changes (small refinements or corrections)

## Key Advantages

✅ **OCR-Powered Precision**: Uses Tesseract OCR for pixel-accurate bounding boxes
✅ **Tight Bounding Boxes**: Wraps tightly around only the changed text elements
✅ **No Hardcoded Patterns**: Works with any UI layout automatically
✅ **Cost-Effective**: Single API call for change detection
✅ **Context-Aware**: AI understands semantic meaning, not just pixel differences
✅ **Fewer False Positives**: Ignores irrelevant positioning variations

## Requirements

- Python 3.7+
- Anthropic API key
- Tesseract OCR (system dependency)
- pytesseract (Python wrapper for Tesseract)
- OpenCV (for image processing)
- PIL/Pillow (for image manipulation)
- python-dotenv (for environment variables)

## Example Use Cases

- UI/UX regression testing
- Design review workflows
- A/B test documentation
- Website change tracking
- E-commerce product page updates
- Documentation for design changes
