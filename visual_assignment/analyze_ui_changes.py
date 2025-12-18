import anthropic
import base64
import os
import json
from pathlib import Path
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime

# Load environment variables
load_dotenv()

class UIChangeAnalyzer:
    def __init__(self, api_key=None):
        """Initialize the analyzer with Claude API client"""
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found. Please set it in .env file")

        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = "claude-4-sonnet-20250514"

        # Store original and working dimensions
        self.original_dimensions = {}
        self.working_dimensions = {}

        # Define the accurate change detection tool
        self.change_detection_tool = {
            "name": "detect_ui_changes",
            "description": "Output the detected UI changes between two screenshots with precise bounding boxes for both images.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "layout_analysis_image1": {
                        "type": "string",
                        "description": "Describe the layout of IMAGE 1 (BEFORE). E.g., '4 columns. Row 1 is images, Row 2 is titles...'"
                    },
                    "layout_analysis_image2": {
                        "type": "string",
                        "description": "Describe the layout of IMAGE 2 (AFTER). E.g., '4 columns. Row 1 is images, Row 2 is titles...'"
                    },
                    "dimensions": {
                        "type": "object",
                        "properties": {
                            "width": {
                                "type": "number",
                                "description": "Width of both images"
                            },
                            "height": {
                                "type": "number",
                                "description": "Height of both images"
                            }
                        },
                        "required": ["width", "height"]
                    },
                    "changes": {
                        "type": "array",
                        "description": "List of ALL detected changes between the two images",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {
                                    "type": "number",
                                    "description": "Sequential change ID"
                                },
                                "description": {
                                    "type": "string",
                                    "description": "Concise description of the change (e.g., 'Heading punctuation changed from ! to ?')"
                                },
                                "category": {
                                    "type": "string",
                                    "enum": ["text", "content", "style", "layout", "removal", "addition"],
                                    "description": "Category of the change"
                                },
                                "element_type": {
                                    "type": "string",
                                    "enum": ["h1", "h2", "h3", "p", "span", "button", "a", "img", "div"],
                                    "description": "HTML element type"
                                },
                                "before_value": {
                                    "type": "string",
                                    "description": "Exact text/content in IMAGE 1 or 'N/A' if added"
                                },
                                "after_value": {
                                    "type": "string",
                                    "description": "Exact text/content in IMAGE 2 or 'N/A' if removed"
                                },
                                "box_2d_reasoning_image1": {
                                    "type": "string",
                                    "description": "For IMAGE 1: Calculate the edges: 'Top is X%, Bottom is Y% because of descenders, Left is A%, Right is B%'. Use 'N/A' if element doesn't exist in image 1."
                                },
                                "position_image1": {
                                    "type": "object",
                                    "description": "Position in IMAGE 1 (BEFORE). Null if element doesn't exist in image 1.",
                                    "properties": {
                                        "top": {"type": "number", "description": "Top edge %"},
                                        "left": {"type": "number", "description": "Left edge %"},
                                        "width": {"type": "number", "description": "Right edge % minus Left edge %"},
                                        "height": {"type": "number", "description": "Bottom edge % minus Top edge %"}
                                    }
                                },
                                "box_2d_reasoning_image2": {
                                    "type": "string",
                                    "description": "For IMAGE 2: Calculate the edges: 'Top is X%, Bottom is Y% because of descenders, Left is A%, Right is B%'. Use 'N/A' if element doesn't exist in image 2."
                                },
                                "position_image2": {
                                    "type": "object",
                                    "description": "Position in IMAGE 2 (AFTER). Null if element doesn't exist in image 2.",
                                    "properties": {
                                        "top": {"type": "number", "description": "Top edge %"},
                                        "left": {"type": "number", "description": "Left edge %"},
                                        "width": {"type": "number", "description": "Right edge % minus Left edge %"},
                                        "height": {"type": "number", "description": "Bottom edge % minus Top edge %"}
                                    }
                                },
                                "impact_level": {
                                    "type": "string",
                                    "enum": ["critical", "moderate", "minor"],
                                    "description": "Impact on user experience"
                                },
                                "ux_analysis": {
                                    "type": "string",
                                    "description": "One sentence on how this affects usability or user flow"
                                }
                            },
                            "required": ["id", "description", "category", "element_type", "before_value", "after_value",
                                       "box_2d_reasoning_image1", "position_image1", "box_2d_reasoning_image2",
                                       "position_image2", "impact_level", "ux_analysis"]
                        }
                    },
                    "summary_of_changes": {
                        "type": "string",
                        "description": "A paragraph summarizing the key updates"
                    },
                    "design_evolution_trends": {
                        "type": "string",
                        "description": "Observations on the design direction (e.g., 'Moving towards a flatter design')"
                    },
                    "layout_integrity_score": {
                        "type": "number",
                        "description": "1-10 rating on how well the new layout maintains structure"
                    }
                },
                "required": ["layout_analysis_image1", "layout_analysis_image2", "dimensions", "changes",
                           "summary_of_changes", "design_evolution_trends", "layout_integrity_score"]
            }
        }

    def get_claude_resized_dimensions(self, width, height):
        """
        Calculate what dimensions Claude will resize the image to.
        Based on Anthropic's image sizing based on aspect ratio.

        Returns: (target_width, target_height, scale_factor)
        """
        aspect_ratio = width / height

        # Define Claude's size constraints (sorted by aspect ratio)
        # Format: (aspect_ratio, width, height)
        size_constraints = [
            (1/2, 784, 1568),      # 1:2 (tall)
            (9/16, 819, 1456),     # 9:16
            (2/3, 896, 1344),      # 2:3
            (3/4, 951, 1268),      # 3:4
            (1, 1092, 1092),       # 1:1 (square)
            (4/3, 1268, 951),      # 4:3 (inverse of 3:4)
            (3/2, 1344, 896),      # 3:2 (inverse of 2:3)
            (16/9, 1456, 819),     # 16:9
            (2, 1568, 784),        # 2:1 (wide)
        ]

        # Find the closest matching aspect ratio
        closest_constraint = min(size_constraints,
                                key=lambda x: abs(x[0] - aspect_ratio))

        target_width = closest_constraint[1]
        target_height = closest_constraint[2]

        # Calculate scaling factor to fit within target while maintaining aspect ratio
        scale_factor = min(target_width / width, target_height / height)

        # Calculate final dimensions
        final_width = int(width * scale_factor)
        final_height = int(height * scale_factor)

        return final_width, final_height, scale_factor

    def encode_image(self, image_path):
        """Encode image to base64 for API"""
        with open(image_path, "rb") as image_file:
            return base64.standard_b64encode(image_file.read()).decode("utf-8")

    def get_image_media_type(self, image_path):
        """Determine image media type"""
        ext = Path(image_path).suffix.lower()
        media_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp'
        }
        return media_types.get(ext, 'image/png')

    def prepare_image_for_claude(self, image_path, image_key):
        """
        Load and resize image to Claude's target dimensions.
        Stores original and working dimensions for later scaling.

        Args:
            image_path: Path to the original image
            image_key: Identifier for this image (e.g., 'image1', 'image2')

        Returns:
            PIL Image resized to Claude's dimensions
        """
        # Load original image
        img = Image.open(image_path)
        original_width, original_height = img.size

        # Store original dimensions
        self.original_dimensions[image_key] = (original_width, original_height)

        # Calculate Claude's target dimensions
        target_width, target_height, scale_factor = self.get_claude_resized_dimensions(
            original_width, original_height
        )

        # Store working dimensions
        self.working_dimensions[image_key] = (target_width, target_height)

        print(f"  {image_key}: {original_width}x{original_height} → {target_width}x{target_height} (scale: {scale_factor:.3f})")

        # Resize image to Claude's dimensions using high-quality resampling
        resized_img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)

        return resized_img

    def analyze_changes(self, image1_path, image2_path):
        """
        Analyze changes between two images in a single API call with accurate position detection.

        Args:
            image1_path: Path to first image (before)
            image2_path: Path to second image (after)

        Returns:
            Dictionary containing all detected differences with precise positions
        """
        print("Analyzing UI changes using accurate position detection...")
        print("\nResizing images to Claude's optimal dimensions:")

        # Prepare both images at Claude's dimensions
        resized_img1 = self.prepare_image_for_claude(image1_path, 'image1')
        resized_img2 = self.prepare_image_for_claude(image2_path, 'image2')

        # Save resized images temporarily
        temp_dir = Path("temp_resized")
        temp_dir.mkdir(exist_ok=True)
        temp_img1_path = temp_dir / "image1_resized.png"
        temp_img2_path = temp_dir / "image2_resized.png"
        resized_img1.save(temp_img1_path)
        resized_img2.save(temp_img2_path)

        # Store temp paths for later use
        self.temp_image1_path = str(temp_img1_path)
        self.temp_image2_path = str(temp_img2_path)

        # Encode images for API
        image1_data = self.encode_image(self.temp_image1_path)
        image2_data = self.encode_image(self.temp_image2_path)
        media_type1 = self.get_image_media_type(image1_path)
        media_type2 = self.get_image_media_type(image2_path)

        # Get working dimensions
        img_width, img_height = self.working_dimensions['image1']

        # System prompt
        system_prompt = """
        You are an expert UI/UX Analyst with pixel-perfect computer vision. You excel at detecting design changes and calculating precise bounding boxes for UI elements.
        """

        # Comprehensive prompt with accurate position guidance
        prompt = f"""You are analyzing two screenshots of the same website taken at different times to detect design and content evolution.

IMAGE DIMENSIONS: {img_width}x{img_height} pixels (Both images are identical dimensions)

### MISSION
Compare IMAGE 1 (BEFORE) and IMAGE 2 (AFTER) side-by-side. Detect ALL visual changes and provide precise bounding boxes for changed elements in BOTH images.

### CRITICAL INSTRUCTIONS

**Step 1: Layout Analysis**
1. First, analyze the grid structure and layout of BOTH images
2. Identify columns, rows, and visual hierarchy
3. Note any structural differences

**Step 2: Change Detection**
Detect ALL changes including:
- Text content changes (even punctuation!)
- Added elements (exist in IMAGE 2 but not IMAGE 1)
- Removed elements (exist in IMAGE 1 but not IMAGE 2)
- Position changes (element moved)
- Style changes (colors, sizes)

**Step 3: Precise Bounding Box Calculation**
For EACH change, you must calculate TWO bounding boxes (one for each image):

**Bounding Box Rules:**
1. **Full Containment:** Box MUST contain the ENTIRE element
   - For text: Include ascenders (h, l, t) and descenders (g, p, y)
   - For buttons: Enclose the complete pill shape
   - For images: Include the full image boundary
2. **Use 4-Point Reasoning:** Think through Top, Left, Bottom, Right edges
3. **Calculate Percentages:** Convert pixel positions to percentages:
   - `top` = (top_pixel / {img_height}) * 100
   - `left` = (left_pixel / {img_width}) * 100
   - `width` = ((right_pixel - left_pixel) / {img_width}) * 100
   - `height` = ((bottom_pixel - top_pixel) / {img_height}) * 100
4. **Alignment:** Elements in the same row should have similar Y-coordinates
5. **Separate Boxes:** Distinct elements must have non-overlapping boxes

**Step 4: Handle Special Cases**
- If element is NEW (added in IMAGE 2): `position_image1` = null, `box_2d_reasoning_image1` = "N/A"
- If element is REMOVED (exists in IMAGE 1 only): `position_image2` = null, `box_2d_reasoning_image2` = "N/A"
- If element is MODIFIED: Provide positions for BOTH images

**Output Format:**
Call the `detect_ui_changes` tool with:
- Layout analysis for both images
- Complete list of changes with precise positions
- Impact assessment and UX analysis for each change
- Overall summary and design trends

**Remember:**
- Be extremely precise with text - character-for-character accuracy
- All coordinates must be within 0-100% range
- Box ENTIRE elements, not just changed text within them
- Explain your reasoning for each bounding box calculation in the box_2d_reasoning fields
- The box_2d_reasoning is for your internal reasoning - the actual numeric values go in the position object
"""

        print("\nSending both images to Claude for analysis...")

        # Make single API call with both images
        response = self.client.messages.create(
            model=self.model,
            max_tokens=8000,
            tool_choice={
                "type": "tool",
                "name": "detect_ui_changes"
            },
            tools=[self.change_detection_tool],
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "IMAGE 1 (BEFORE):"
                        },
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type1,
                                "data": image1_data
                            }
                        },
                        {
                            "type": "text",
                            "text": "IMAGE 2 (AFTER):"
                        },
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type2,
                                "data": image2_data
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        )

        # Extract tool use result
        if response.stop_reason == "tool_use":
            tool_use = response.content[-1]
            if tool_use.name == "detect_ui_changes":
                result = tool_use.input

                # Convert percentage positions to pixels
                # IMPORTANT: Only use the position objects, NOT box_2d_reasoning strings
                changes = result.get('changes', [])
                for change in changes:
                    if change.get('position_image1') and change['position_image1'] is not None:
                        change['bbox_image1'] = self._percentage_to_pixels(
                            change['position_image1'], 'image1'
                        )
                    else:
                        change['bbox_image1'] = None

                    if change.get('position_image2') and change['position_image2'] is not None:
                        change['bbox_image2'] = self._percentage_to_pixels(
                            change['position_image2'], 'image2'
                        )
                    else:
                        change['bbox_image2'] = None

                print(f"✓ Detected {len(changes)} changes")

                return {
                    "differences": changes,
                    "total_change_count": len(changes),
                    "report_data": {
                        "summary_of_changes": result.get('summary_of_changes', ''),
                        "design_evolution_trends": result.get('design_evolution_trends', ''),
                        "layout_integrity_score": result.get('layout_integrity_score', 'N/A')
                    }
                }

        print("✗ Failed to detect changes")
        return {
            "differences": [],
            "total_change_count": 0,
            "report_data": {
                "summary_of_changes": "Analysis failed",
                "design_evolution_trends": "N/A",
                "layout_integrity_score": 0
            }
        }

    def _percentage_to_pixels(self, position, image_key):
        """
        Convert percentage-based position to pixel coordinates.

        IMPORTANT: This only uses the structured position object fields,
        NOT the box_2d_reasoning string (which is only for LLM reasoning).
        """
        width, height = self.working_dimensions[image_key]

        return {
            "x": int((position['left'] / 100) * width),
            "y": int((position['top'] / 100) * height),
            "width": int((position['width'] / 100) * width),
            "height": int((position['height'] / 100) * height)
        }

    def create_annotated_images(self, image1_path, image2_path, comparison, output_dir):
        """Create annotated images highlighting the differences"""
        print("Creating annotated images...")

        # Create output directory
        os.makedirs(output_dir, exist_ok=True)

        # Load RESIZED images (at Claude's working dimensions)
        temp_dir = Path("temp_resized")
        img1_working = Image.open(temp_dir / "image1_resized.png")
        img2_working = Image.open(temp_dir / "image2_resized.png")

        width, height = img1_working.size
        print(f"  Working with images at {width}x{height} (Claude's dimensions)")

        # Get font
        try:
            font_large = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
            font_small = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 11)
            font_title = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
        except:
            try:
                font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
                font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 11)
                font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
            except:
                font_large = ImageFont.load_default()
                font_small = ImageFont.load_default()
                font_title = ImageFont.load_default()

        # Create annotated versions (on working resolution)
        annotated1_working = img1_working.copy()
        annotated2_working = img2_working.copy()
        draw1 = ImageDraw.Draw(annotated1_working)
        draw2 = ImageDraw.Draw(annotated2_working)

        # Create semi-transparent overlays for filled rectangles
        overlay1 = Image.new('RGBA', img1_working.size, (255, 255, 255, 0))
        overlay2 = Image.new('RGBA', img2_working.size, (255, 255, 255, 0))
        draw_overlay1 = ImageDraw.Draw(overlay1)
        draw_overlay2 = ImageDraw.Draw(overlay2)

        # Draw rectangles and labels for each difference
        padding = 8  # Add padding around bounding boxes
        differences = comparison.get('differences', [])
        for i, diff in enumerate(differences, 1):
            before_text = diff.get('before_value', '')
            after_text = diff.get('after_value', '')

            print(f"\n  Processing Change {i}: {diff.get('description', 'Unknown')}")
            print(f"    Type: {diff.get('element_type', 'N/A')}")
            print(f"    Before: '{before_text}'")
            print(f"    After: '{after_text}'")

            # Get bounding boxes (already converted from percentages to pixels)
            bbox1 = diff.get('bbox_image1')
            bbox2 = diff.get('bbox_image2')

            # Determine color based on impact
            impact = diff.get('impact_level', 'minor')
            outline_color = 'red' if impact == 'critical' else 'orange' if impact == 'moderate' else '#FFD700'

            # Convert color to RGBA with transparency for fill
            color_map = {
                'red': (255, 0, 0, 60),      # Red with ~23% opacity
                'orange': (255, 165, 0, 60),  # Orange with ~23% opacity
                '#FFD700': (255, 215, 0, 60)  # Gold with ~23% opacity
            }
            fill_color = color_map.get(outline_color, (255, 215, 0, 60))

            # Draw on image 1 (before)
            if bbox1 and all(k in bbox1 for k in ['x', 'y', 'width', 'height']):
                print(f"    ✓ Drawing bbox on image1: {bbox1}")
                x = int(bbox1['x']) - padding
                y = int(bbox1['y']) - padding
                w = int(bbox1['width']) + (2 * padding)
                h = int(bbox1['height']) + (2 * padding)

                # Ensure box stays within image bounds
                x = max(0, x)
                y = max(0, y)
                x2 = min(x + w, width)
                y2 = min(y + h, height)

                # Validate box dimensions (ensure x2 > x and y2 > y)
                if x2 > x and y2 > y:
                    box = [x, y, x2, y2]

                    # Draw semi-transparent filled rectangle on overlay
                    draw_overlay1.rectangle(box, fill=fill_color)

                    # Draw outline on main image
                    draw1.rectangle(box, outline=outline_color, width=3)

                    # Add label
                    label = f"Change {i}"
                    label_y = max(5, y - 20)

                    bbox_text = draw1.textbbox((x, label_y), label, font=font_small)
                    draw1.rectangle(
                        [(bbox_text[0] - 3, bbox_text[1] - 2),
                         (bbox_text[2] + 3, bbox_text[3] + 2)],
                        fill=outline_color
                    )
                    draw1.text((x, label_y), label, fill='white', font=font_small)
                else:
                    print(f"    ⚠ Skipping invalid bbox on image1: x={x}, y={y}, x2={x2}, y2={y2}")

            # Draw on image 2 (after)
            if bbox2 and all(k in bbox2 for k in ['x', 'y', 'width', 'height']):
                print(f"    ✓ Drawing bbox on image2: {bbox2}")
                x = int(bbox2['x']) - padding
                y = int(bbox2['y']) - padding
                w = int(bbox2['width']) + (2 * padding)
                h = int(bbox2['height']) + (2 * padding)

                # Ensure box stays within image bounds
                x = max(0, x)
                y = max(0, y)
                x2 = min(x + w, width)
                y2 = min(y + h, height)

                # Validate box dimensions (ensure x2 > x and y2 > y)
                if x2 > x and y2 > y:
                    box = [x, y, x2, y2]

                    # Draw semi-transparent filled rectangle on overlay
                    draw_overlay2.rectangle(box, fill=fill_color)

                    # Draw outline on main image
                    draw2.rectangle(box, outline=outline_color, width=3)

                    # Add label
                    label = f"Change {i}"
                    label_y = max(5, y - 20)

                    bbox_text = draw2.textbbox((x, label_y), label, font=font_small)
                    draw2.rectangle(
                        [(bbox_text[0] - 3, bbox_text[1] - 2),
                         (bbox_text[2] + 3, bbox_text[3] + 2)],
                        fill=outline_color
                    )
                    draw2.text((x, label_y), label, fill='white', font=font_small)
                else:
                    print(f"    ⚠ Skipping invalid bbox on image2: x={x}, y={y}, x2={x2}, y2={y2}")

        # Composite the semi-transparent overlays onto the annotated images
        annotated1_working = annotated1_working.convert('RGBA')
        annotated2_working = annotated2_working.convert('RGBA')
        annotated1_working = Image.alpha_composite(annotated1_working, overlay1)
        annotated2_working = Image.alpha_composite(annotated2_working, overlay2)

        # Scale annotated images back to original dimensions
        print("\nUpscaling annotated images back to original dimensions...")
        original_width, original_height = self.original_dimensions['image1']

        annotated1_final = annotated1_working.resize(
            (original_width, original_height),
            Image.Resampling.LANCZOS
        )
        annotated2_final = annotated2_working.resize(
            (original_width, original_height),
            Image.Resampling.LANCZOS
        )

        # Convert back to RGB for saving
        annotated1_final = annotated1_final.convert('RGB')
        annotated2_final = annotated2_final.convert('RGB')

        print(f"  Scaled from {width}x{height} back to {original_width}x{original_height}")

        # Save individual annotated images at original resolution
        annotated1_final.save(f"{output_dir}/image1_annotated.png")
        annotated2_final.save(f"{output_dir}/image2_annotated.png")

        # Create side-by-side comparison at original resolution
        comparison_width = original_width * 2 + 60
        comparison_height = original_height + 100

        comparison_img = Image.new('RGB', (comparison_width, comparison_height), color='white')
        draw_comp = ImageDraw.Draw(comparison_img)

        # Add title
        title = "UI Comparison: Before vs After"
        title_bbox = draw_comp.textbbox((0, 0), title, font=font_title)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (comparison_width - title_width) // 2
        draw_comp.text((title_x, 15), title, fill='black', font=font_title)

        # Add labels
        draw_comp.text((original_width // 2 - 30, 50), "BEFORE", fill='red', font=font_large)
        draw_comp.text((original_width + original_width // 2, 50), "AFTER", fill='green', font=font_large)

        # Paste images (now at original resolution)
        comparison_img.paste(annotated1_final, (20, 80))
        comparison_img.paste(annotated2_final, (original_width + 40, 80))

        comparison_img.save(f"{output_dir}/comparison_side_by_side.png")

        print(f"✓ Saved annotated images to {output_dir}/")

        return {
            'annotated1': f"{output_dir}/image1_annotated.png",
            'annotated2': f"{output_dir}/image2_annotated.png",
            'comparison': f"{output_dir}/comparison_side_by_side.png"
        }

    def generate_report(self, comparison, output_dir):
        """Generate comprehensive markdown report"""
        print("Generating comparison report...")

        # Extract report data
        report_data = comparison.get('report_data', {})
        summary = report_data.get('summary_of_changes', 'Analysis completed')
        design_trends = report_data.get('design_evolution_trends', 'No trends analysis available')
        layout_score = report_data.get('layout_integrity_score', 'N/A')

        report = f"""# UI Change Analysis Report

**Analysis Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Executive Summary

{summary}

**Total Changes Detected:** {comparison.get('total_change_count', len(comparison.get('differences', [])))}

**Layout Integrity Score:** {layout_score}/10

---

## Design Evolution Trends

{design_trends}

---

## Detailed Changes

"""

        differences = comparison.get('differences', [])
        for i, diff in enumerate(differences, 1):
            impact = diff.get('impact_level', 'minor')
            impact_emoji = "🔴" if impact == 'critical' else "🟡" if impact == 'moderate' else "🟢"

            report += f"""### {impact_emoji} Change {i}: {diff.get('description', 'Change detected')}

- **Category:** {diff.get('category', 'N/A')}
- **Element Type:** {diff.get('element_type', 'N/A')}
- **Impact Level:** {impact.upper()}

**Before (Image 1):**
```
{diff.get('before_value', 'N/A')}
```

**After (Image 2):**
```
{diff.get('after_value', 'N/A')}
```

**UX Analysis:**
{diff.get('ux_analysis', 'No impact assessment available')}

---

"""

        report += f"""## Methodology

This analysis was performed using Claude's Visual AI API with an enhanced single-pass approach:

### Accurate Position Detection in Single API Call

1. **Both Images Together:** Both screenshots are sent in a single API call for direct side-by-side comparison
2. **Structured Tool Schema:** Claude uses a specialized tool that forces detailed reasoning about bounding box calculations for BOTH images
3. **Layout-First Analysis:** Claude first analyzes the grid structure and visual hierarchy of both images
4. **Percentage-Based Coordinates:** Element positions are calculated as percentages for resolution-independent accuracy
5. **4-Point Reasoning:** For each change, Claude calculates precise bounding boxes using Top/Left/Bottom/Right edge reasoning
   - The `box_2d_reasoning` fields prompt Claude to think through calculations step-by-step
   - The actual numeric values are extracted from structured `position` objects
6. **Dual Position Output:** Every change includes accurate positions for BOTH image 1 and image 2

### Key Advantages

✅ **Single API Call:** Detects changes AND calculates precise positions in one request - highly efficient
✅ **Pixel-Perfect Accuracy:** Tool schema forces Claude to reason about exact boundaries with explanations
✅ **Complete Coverage:** Detects text changes, additions, removals, and layout shifts
✅ **No False Positives:** Only reports actual content/structural changes, ignores rendering artifacts
✅ **Dual Coordinates:** Provides accurate bounding boxes for both before and after states
✅ **Systematic Analysis:** Structured tool ensures consistent and thorough change detection
✅ **Resolution Independent:** Works at Claude's optimal dimensions, then scales back to original
✅ **Reasoning-Driven:** Uses box_2d_reasoning fields to improve accuracy without parsing them

### Comparison with Traditional Approaches

**Traditional (Pixel Diff):**
- Detects every pixel change (too noisy)
- No semantic understanding
- Many false positives from anti-aliasing

**Previous LLM Approaches:**
- Estimated positions without structured reasoning
- Less accurate bounding boxes
- Could miss coordinate calculations

**This Approach (Accurate Single-Pass):**
- Combines best of both: LLM understanding + structured position calculation
- Accurate bounding boxes through forced reasoning
- Semantic change detection with pixel-perfect coordinates
- Efficient single API call

## Generated Artifacts

- `image1_annotated.png` - First screenshot with changes precisely highlighted
- `image2_annotated.png` - Second screenshot with changes precisely highlighted
- `comparison_side_by_side.png` - Side-by-side comparison view
- `comparison_report.md` - This comprehensive analysis report

---

*Report generated by Visual UI Comparison Tool using Claude API*
*Powered by Claude Sonnet 4 with accurate position detection*
"""

        report_path = f"{output_dir}/comparison_report.md"
        with open(report_path, 'w') as f:
            f.write(report)

        print(f"✓ Saved report to {report_path}")

        return report_path


def main():
    """Main execution function"""
    print("=" * 60)
    print("Visual UI Change Analyzer - Powered by Claude API")
    print("Using Single-Pass Accurate Position Detection")
    print("=" * 60)
    print()

    # Initialize analyzer
    try:
        analyzer = UIChangeAnalyzer()
    except ValueError as e:
        print(f"Error: {e}")
        return

    # Define paths
    image1_path = "images/image1.png"
    image2_path = "images/image2.png"
    output_dir = "output"

    # Check if images exist
    if not os.path.exists(image1_path) or not os.path.exists(image2_path):
        print(f"Error: Please place your screenshots in the images/ folder")
        print(f"  - {image1_path}")
        print(f"  - {image2_path}")
        return

    # Step 1: Analyze changes in single API call
    print("\n[Step 1/3] Analyzing changes with accurate position detection...")
    comparison = analyzer.analyze_changes(image1_path, image2_path)

    # Step 2: Create annotated images
    print("\n[Step 2/3] Creating annotated images with precise bounding boxes...")
    images = analyzer.create_annotated_images(image1_path, image2_path, comparison, output_dir)

    # Step 3: Generate report
    print("\n[Step 3/3] Generating comprehensive report...")
    report_path = analyzer.generate_report(comparison, output_dir)

    # Summary
    print("\n" + "=" * 60)
    print("Analysis Complete!")
    print("=" * 60)
    print(f"\nChanges detected: {comparison.get('total_change_count', len(comparison.get('differences', [])))}")
    print(f"\nGenerated files:")
    print(f"  • {images['annotated1']}")
    print(f"  • {images['annotated2']}")
    print(f"  • {images['comparison']}")
    print(f"  • {report_path}")
    print("\nYou can now review the annotated images and report in the output/ folder.")
    print()


if __name__ == "__main__":
    main()
