# ... (Keep PERSONAL_INFO, APPLICATION_FLOW, URLS_TO_APPLY, and logging config from before) ...
import asyncio
from playwright.async_api import async_playwright, Page, Locator
import logging
import os
import time

# ...
import asyncio
from playwright.async_api import async_playwright, Page, Locator
import logging
import os
import time

# --- 1. CONFIGURE YOUR PERSONAL INFORMATION HERE ---
PERSONAL_INFO = {
    "full_name": "Alex Doe",
    "email": "alex.doe.professional@email.com",
    "phone": "123-456-7890",
    "linkedin": "https://linkedin.com/in/alexdoe",
    "github": "https://github.com/alexdoe",
    "location": "San Francisco, CA",
    "work_authorization": "Yes", # The visible text of the radio button/option
    "sponsorship": "No", # The visible text of the radio button/option
    "disability_status": "No, I don't have a disability", # The visible text of the option
    "veteran_status": "I am not a protected veteran", # The visible text of the option

    # IMPORTANT: Use absolute paths for file uploads
    "resume_path": "/Users/alexdoe/Documents/resumes/AlexDoe_Resume_Backend.pdf",
    
    # Values for complex inputs
    "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "AWS"],
    "cover_letter_text": "Dear Hiring Manager,\nI am very interested in this opportunity..."
}


# --- 2. CONFIGURE THE UNIVERSAL APPLICATION FLOW ---
# This is the "brain" of the bot. It's a sequence of generic steps.
# The bot will attempt each step on every application page. It will
# gracefully skip any steps where the label is not found.
APPLICATION_FLOW = [
    # --- Basic Information ---
    {"action": "fill", "label": "Full Name", "value_key": "full_name"},
    {"action": "fill", "label": "First Name", "value_key": "full_name"}, # For forms that split name
    {"action": "fill", "label": "Email", "value_key": "email"},
    {"action": "fill", "label": "Phone", "value_key": "phone"},
    {"action": "fill", "label": "Current Location", "value_key": "location"},

    # --- Professional Links & Resume ---
    {"action": "fill", "label": "LinkedIn Profile", "value_key": "linkedin"},
    {"action": "fill", "label": "GitHub URL", "value_key": "github"},
    {"action": "upload", "label": "Resume", "value_key": "resume_path"},
    {"action": "upload", "label": "Attach Resume", "value_key": "resume_path"},
    {"action": "upload", "label": "CV", "value_key": "resume_path"},

    # --- Common Application Questions (Radio/Select) ---
    {"action": "choose", "label": "Are you legally authorized to work", "value_key": "work_authorization"},
    {"action": "choose", "label": "Will you now or in the future require sponsorship", "value_key": "sponsorship"},
    
    # --- Complex Inputs ---
    {"action": "fill_tags", "label": "Skills", "value_key": "skills"},
    {"action": "fill_rich_text", "label": "Cover Letter", "value_key": "cover_letter_text"},

    # --- Diversity & Inclusion (often at the end) ---
    {"action": "choose", "label": "Veteran Status", "value_key": "veteran_status"},
    {"action": "choose", "label": "Disability Status", "value_key": "disability_status"},
]

# --- 3. ADD THE JOB APPLICATION URLS YOU WANT TO APPLY TO ---
URLS_TO_APPLY = [
    "https://jobs.lever.co/openai/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", # Example URL
    "https://boards.greenhouse.io/openai/jobs/xxxxxxxx", # Example URL
    # Add more URLs here
]

# --- Configure Logging ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')


class FormFiller:
    """A robust, universal form filler powered by Playwright, now with an advanced locator engine."""
    def __init__(self, page: Page):
        self.page = page
        self.logger = logging.getLogger(f"Page-{page.url.split('/')[-1] or page.url.split('/')[-2]}")

    async def _find_locator_by_label(self, label: str) -> Locator | None:
        """
        Finds a form element locator by its visible label using a series of advanced strategies.
        This engine can handle complex parent-child and nested sibling relationships.
        """
        self.logger.info(f"--- Locating element for label: '{label}' ---")
        
        # --- Define Target Tags ---
        target_tags = "self::input or self::select or self::textarea"

        # === STRATEGY 1: Playwright's Native `get_by_label` (Fastest and Best for Standard Forms) ===
        # This handles <label for="id"> and standard ARIA attributes perfectly.
        try:
            locator = self.page.get_by_label(label, exact=False)
            await locator.wait_for(state="attached", timeout=1000)
            if await locator.count() > 0:
                self.logger.info("Strategy 1 (Native get_by_label) SUCCEEDED.")
                return locator.first
        except Exception:
            self.logger.warning("Strategy 1 (Native get_by_label) failed.")

        # === STRATEGY 2: Common Ancestor (The Most Powerful and Versatile Strategy) ===
        # Finds the closest common ancestor that contains both the label text and the input field.
        # This solves complex nested structures from modern frameworks (React, Vue, etc.).
        # HTML Example: <div><div><label>Name</label></div><div><input /></div></div>
        try:
            xpath = f"""
                (//*[normalize-space()='{label}']/ancestor::*[.//*[{target_tags}]])[last()]
                /descendant::*[{target_tags}][1]
            """
            locator = self.page.locator(xpath)
            await locator.wait_for(state="attached", timeout=1500)
            if await locator.count() > 0:
                self.logger.info("Strategy 2 (Common Ancestor) SUCCEEDED.")
                return locator.first
        except Exception:
            self.logger.warning("Strategy 2 (Common Ancestor) failed.")

        # === STRATEGY 3: Sibling Relationship (Simple Wrapper Divs) ===
        # For when the label and input are siblings, possibly with other elements between them.
        # HTML Example: <label>Name</label><span>...</span><input />
        try:
            xpath = f"//*[normalize-space()='{label}']/following-sibling::*[{target_tags}][1]"
            locator = self.page.locator(xpath)
            await locator.wait_for(state="attached", timeout=1000)
            if await locator.count() > 0:
                self.logger.info("Strategy 3 (Sibling) SUCCEEDED.")
                return locator.first
        except Exception:
            self.logger.warning("Strategy 3 (Sibling) failed.")
            
        self.logger.error(f"All locator strategies FAILED for label: '{label}'.")
        return None
    
    # All other methods (fill, choose, upload, etc.) remain IDENTICAL.
    # They automatically benefit from the smarter _find_locator_by_label engine.
    async def fill(self, label: str, value: str):
        locator = await self._find_locator_by_label(label)
        if locator:
            try:
                # Add a wait for the element to be visible and editable
                await locator.wait_for(state="visible", timeout=3000)
                await locator.wait_for(state="editable", timeout=3000)
                await locator.fill(value)
                self.logger.info(f"Successfully filled '{label}'.")
            except Exception as e:
                self.logger.error(f"Failed to fill '{label}': {e}")
    
    async def choose(self, label: str, option_text: str):
        locator = await self._find_locator_by_label(label)
        if locator:
            try:
                if await locator.tag_name() == 'select':
                    await locator.select_option(label=option_text)
                else:
                    option_locator = self.page.get_by_text(option_text, exact=True).or_(self.page.get_by_label(option_text, exact=False))
                    await option_locator.first.check()
                self.logger.info(f"Successfully chose '{option_text}' for '{label}'.")
            except Exception as e:
                self.logger.error(f"Failed to choose '{option_text}' for '{label}': {e}")
    
    async def upload(self, label: str, file_path: str):
        if not os.path.exists(file_path):
            self.logger.error(f"File not found: {file_path}. Skipping upload for '{label}'.")
            return
        
        # In Playwright, it's often more reliable to find the "Upload" button/area
        # and trigger the file chooser, rather than finding a hidden input element.
        try:
            # We look for the label text, which is what the user sees
            locator = self.page.get_by_text(label, exact=False)
            if await locator.count() == 0:
                 # Fallback if the text itself is not the locator
                 locator = await self._find_locator_by_label(label)

            if locator:
                async with self.page.expect_file_chooser() as fc_info:
                    await locator.first.click()
                file_chooser = await fc_info.value
                await file_chooser.set_files(file_path)
                self.logger.info(f"Successfully initiated upload for '{label}'.")

        except Exception as e:
            self.logger.error(f"Failed to upload for '{label}': {e}")

# ... The rest of the script (apply_to_job, main, etc.) is unchanged ...
async def apply_to_job(url: str, personal_info: dict, flow: list):
    """The main task for a single job application."""
    logger = logging.getLogger(url.split('/')[2]) # Log with the company domain
    logger.info(f"Starting application process for: {url}")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=50) # Use headless=True for production
        page = await browser.new_page()
        
        try:
            await page.goto(url, timeout=60000, wait_until='domcontentloaded')
            filler = FormFiller(page)

            for step in flow:
                action = step["action"]
                label = step["label"]
                value = personal_info.get(step["value_key"])

                if value is None:
                    logger.warning(f"No value found in PERSONAL_INFO for key '{step['value_key']}'. Skipping step '{label}'.")
                    continue
                
                method = getattr(filler, action, None)
                if callable(method):
                    await method(label, value)
                else:
                    logger.error(f"Unknown action '{action}' in application flow.")
            
            logger.info("Reached end of configured flow. Pausing for final review.")
            time.sleep(10)

        except Exception as e:
            logger.critical(f"A critical error occurred during the application process: {e}")
        finally:
            await browser.close()
            logger.info(f"Finished application process for: {url}")


async def main():
    start_time = time.time()
    tasks = [apply_to_job(url, PERSONAL_INFO, APPLICATION_FLOW) for url in URLS_TO_APPLY]
    await asyncio.gather(*tasks)
    end_time = time.time()
    logging.info(f"Completed all applications in {end_time - start_time:.2f} seconds.")


if __name__ == "__main__":
    if not os.path.exists(PERSONAL_INFO["resume_path"]):
        logging.error("FATAL: Resume file not found at the specified path. Please check `PERSONAL_INFO`.")
    else:
        asyncio.run(main())


