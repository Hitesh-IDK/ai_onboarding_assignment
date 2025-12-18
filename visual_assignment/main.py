import os
from anthropic import Anthropic
import base64
import cv2
from PIL import Image, ImageDraw

from dotenv import load_dotenv
load_dotenv()

client = Anthropic()
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")


def encode_image(image_path):
    """Encode image to base64 for API"""
    with open(image_path, "rb") as image_file:
        return base64.standard_b64encode(image_file.read()).decode("utf-8")

print_result_tool = {
  "name": "print_result",
  "description": "Output the detected UI elements with precise bounding boxes.",
  "input_schema": {
    "type": "object",
    "properties": {
      "layout_analysis": {
        "type": "string",
        "description": "Describe the columns and rows you see. E.g., '4 columns. Row 1 is images, Row 2 is titles...'"
      },
      "size": {
        "type": "object",
        "properties": {
             "height": {
                  "type": "number",
                  "description": "Height of the image processed"
             },
             "width": {
                  "type": "number",
                  "description": "Width of the image processed"
             }
        }
      },
      "elements": {
        "type": "array",
        "items": {
          "type": "object",
          "properties": {
            "tag": {
              "type": "string",
              "enum": ["h1", "h2", "h3", "p", "span", "button", "a", "img"]
            },
            "content": {
              "type": "string"
            },
            "box_2d_reasoning": {
              "type": "string",
              "description": "Calculate the edges: 'Top is X%, Bottom is Y% because of descenders, Left is A%, Right is B%'."
            },
            "position": {
              "type": "object",
              "properties": {
                "top": { "type": "number", "description": "Top edge %" },
                "left": { "type": "number", "description": "Left edge %" },
                "width": { "type": "number", "description": "Right edge % minus Left edge %" },
                "height": { "type": "number", "description": "Bottom edge % minus Top edge %" }
              },
              "required": ["top", "left", "width", "height"]
            }
          },
          "required": ["tag", "content", "box_2d_reasoning", "position"]
        }
      }
    },
    "required": ["layout_analysis", "elements"]
  }
}

def get_claude_resized_dimensions(width, height):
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

def prepare_image_for_claude(image_path, image_key):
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
        # self.original_dimensions[image_key] = (original_width, original_height)

        # Calculate Claude's target dimensions
        target_width, target_height, scale_factor = get_claude_resized_dimensions(
            original_width, original_height
        )

        # Store working dimensions
        # self.working_dimensions[image_key] = (target_width, target_height)

        print(f"  {image_key}: {original_width}x{original_height} → {target_width}x{target_height} (scale: {scale_factor:.3f})")

        # Resize image to Claude's dimensions using high-quality resampling
        resized_img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
        resized_img.save("./resized/image1.png")
        return resized_img


def draw_enclosing_boxes(image_path, data):
    # image = prepare_image_for_claude(image_path=image_path, image_key=1)
    image = Image.open(image_path)

    draw = ImageDraw.Draw(image)
    img_w, img_h = image.size

    padding = 20

    # 3. Iterate and Draw
    for item in data['elements']:
        pos = item['position']
        
        # Convert percentages to pixels
        base_x = (pos['left'] / 100) * img_w
        base_y = (pos['top'] / 100) * img_h
        base_w = (pos['width'] / 100) * img_w
        base_h = (pos['height'] / 100) * img_h
        
        # Calculate box coordinates [x0, y0, x1, y1]
        # x1 = left + width
        # y1 = top + height

        x0 = base_x - padding
        y0 = base_y - padding
        x1 = base_x + base_w + padding
        y1 = base_y + base_h + padding

        #Safety Check (Optional but recommended)
        # This prevents the box from drawing off the canvas if padding is large
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(img_w, x1)
        y1 = min(img_h, y1)

        box = [x0, y0, x1, y1]
        
        # Draw Rectangle
        # outline="green" sets the color
        # width=3 sets the line thickness
        draw.rectangle(box, outline="green", width=3)
        
        # Optional: Draw Label text
        # You might need to load a font if the default is too small
        # font = ImageFont.truetype("arial.ttf", 20) 
        draw.text((base_x, base_y - 15), item['tag'], fill="black")

    # 4. Show or Save
    # image.show()
    image.save("./manual/output_pil.png")

def main():
    prepare_image_for_claude("./images/image1.png", 1)
    image1Base64 = encode_image("./resized/image1.png")
    # image2Base64 = encode_image("./images/image2.png")

    systemPrompt = """
    You are an expert UI/UX technologist with pixel-perfect computer vision. You excel at reverse-engineering website layouts from screenshots.
    """

    prompt = """
    You are a Frontend QA AI. Your task is to extract a precise list of UI elements from the provided website screenshot for automation testing.

    **Step 1: Grid & Layout Analysis (Internal Monologue)**
    Before extracting elements, analyze the structure:
    1. Identify the container boundaries for each major column (e.g., "AirPods 4", "AirPods Pro 2", etc.).
    2. Recognize that this is a grid layout. Elements in the same row (e.g., all "Buy" buttons) should have similar Y-coordinates.
    3. Establish the visual hierarchy: Headers > Images > Titles > Prices > Buttons.

    **Step 2: Extraction & Bounding Box Rules**
    For every visible element, calculate its position using **4-point coordinates** (Top, Left, Bottom, Right) to ensure a tight fit, then convert to the required format.

    **Strict Bounding Box Guidelines:**
    1. **Full Containment:** The box MUST contain the entire element.
    - For text: Extend the top for ascenders (h, l, t) and the bottom for descenders (g, p, y). **Do not cut through text.**
    - For buttons: The box must enclose the visible colored pill shape completely.
    2. **No Overlap:** Distinct elements (like the Price vs. the 'Buy' button) must have separate, non-overlapping boxes.
    3. **Alignment Check:** The "Buy" button is physically below the price. Its Top coordinate must be greater than the Price's Bottom coordinate.

    **Output Format:**
    Call the `print_result` tool with the list of detected elements.
    - **tag**: The semantic HTML tag (h1, h3, p, span, button, a, img).
    - **content**: The visible text or alt-text.
    - **position**:
    - `top`: Distance from top edge (%).
    - `left`: Distance from left edge (%).
    - `width`: Distance from left edge to right edge (%).
    - `height`: Distance from top edge to bottom edge (%).
    """

    response = client.messages.create(
        model="claude-4-sonnet-20250514", 
        max_tokens=8000, 
        tool_choice={
            "type": "tool",
            "name": "print_result"
        },
        tools=[print_result_tool],
        system=systemPrompt, messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": image1Base64
                    }
                },
                # {
                #     "type": "image",
                #     "source": {
                #         "type": "base64",
                #         "media_type": "image/png",
                #         "data": image2Base64
                #     }
                # },
                {
                    "type": "text",
                    "text": prompt
                }
            ]
        }
    ])    
    print(response)

    if not response.stop_reason == "tool_use":
        print("Something went wrong!")
        return
    
    tool_use = response.content[-1]
    tool_name = tool_use.name
    tool_input = tool_use.input

    if not tool_name == "print_result":
        print("Tool usage is invalid! No such tool as: ", tool_name)
        return 
    
    draw_enclosing_boxes(image_path="./resized/image1.png", data=tool_input)


if __name__ == "__main__":
    main()
