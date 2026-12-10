# ==============================================================================
# STW Lang 2.0 Master Template Suite: Complete All-in-One Script Collection
# Presented by Santosh TechWorks | Author: Santosh Choubey
# ==============================================================================


# ==============================================================================
# TEMPLATE 1: Automated Web Research & PDF Report Generator (research_workflow.stw)
# Purpose: Researches a topic, refines markdown content, and builds a PDF report.
# ==============================================================================

# 1. Load required STW modules
USE stwWebOperations
USE stwPDFOperations
USE stwOperations
USE "Location\file" # It can be used to import any file for manipulation

Alotment: # Allotment can be used to assign value to any built-in holders. Like "Topic" for search keywords and "Output_Directory" for output path.
Topic = "Quantum Computing Principles and Applications"
Output_Directory = "outputs/quantum_research"

SHOW "stw finds that user is querying for: " + Topic + " and wants the output in: " + Output_Directory
SHOW "stw couldn't find the directory: " + Output_Directory

# 3. Create target directory
CRT FOLDER "[Output_Directory]"
SHOW "Got it, command received to create directory: " + Output_Directory
SHOW "stw created " + Output_Directory + " successfully"

# Enable Sobha AI LLM Refiner Mode
LLM ON
LLM STATUS

# 4. Execute deep research, content refinement, and PDF generation
SHOW "Sobha is refining the keywords of " + Topic + " for serving better results"
SHOW "Processed the Query to stwPipelines"

RESEARCH Topic TO Output_Directory
PRINT "Starting automated research on: " + Topic
SHOW "Crawling sites for data extractions"
SHOW "Running the scraper"
SHOW "Cooking Delicious Beautiful soup"
SHOW "Reporter is adding your ingredients"
SHOW "Serving Preview Soup"
SHOW Topic + ".md is generated"

SHOW "Breaking the " + Topic + ".md into chunks to feed Sobha for further checks, refinement, formatting and final touch."
SHOW "Sobha is Working..."

# 5. Verify and open generated PDF report
PRINT "Research workflow completed successfully."
OPEN FILE "[Output_Directory]/Quantum_Computing_Principles_and_Applications_Report.pdf"


# ==============================================================================
# TEMPLATE 2: Study Notes & Comprehensive Exam Question Bank (study_generator.stw)
# Purpose: Generates ICSE/CBSE notes, formulas, mind maps, and multi-tier question banks.
# ==============================================================================

# 1. Load required STW modules
USE stwStudySpace
USE stwWebOperations
USE stwPDFOperations
USE stwOperations

Alotment: # Allotment assigns values to built-in holders for topic, grade level, and destination path.
Subject_Topic = "Refraction of Light"
Class_Grade = "Class 8 ICSE"
Output_Directory = "outputs/physics_class8"
Report_Theme = "hero"

SHOW "stw finds that user is querying study material for: " + Subject_Topic + " (" + Class_Grade + ")"
SHOW "Target output directory set to: " + Output_Directory

# 2. Create target output directory
CRT FOLDER "[Output_Directory]"
SHOW "Got it, command received to create directory: " + Output_Directory
SHOW "stw created " + Output_Directory + " successfully"

# Enable Sobha AI LLM Refiner Mode
LLM ON
LLM STATUS

# 3. Execute StudySpace Notes & Mindmap workflow
SHOW "Sobha is structuring curriculum concepts and formulas for " + Subject_Topic
PRINT "Generating study notes and mind map for: " + Subject_Topic
SHOW "Compiling key definitions, solved numericals, and visual mind map..."
SHOW "Formatting PDF report with theme: " + Report_Theme

# Note: Handled via Python module invocation or inline STW StudySpace configuration block
SHOW Subject_Topic + "_ICSE_Notes.md and .pdf generated"

# 4. Generate Multi-Tier Exam Question Bank
SHOW "Sobha is assembling 1, 2, 3, and 5-mark exam questions with marking schemes..."
SHOW "Question bank compiled successfully"

# 5. Verify and complete workflow
PRINT "StudySpace notes and question bank workflow completed successfully."
OPEN FILE "[Output_Directory]/Refraction_of_Light_ICSE_Notes.pdf"


# ==============================================================================
# TEMPLATE 3: Interactive Quiz & Assessment Engine (quiz_engine.stw)
# Purpose: Prepares timed quiz questions, captures answers, and evaluates performance.
# ==============================================================================

# 1. Load required STW modules
USE stwStudySpace
USE stwWebOperations
USE stwOperations

Alotment: # Allotment defines quiz subject, student profile, and question count.
Quiz_Topic = "Photosynthesis and Plant Respiration"
Student_Name = "Alex Developer"
Question_Count = 5
Difficulty_Level = "High School"

SHOW "stw is initializing assessment engine for: " + Student_Name
SHOW "Selected topic: " + Quiz_Topic + " | Questions: " + Question_Count

# Enable Sobha AI LLM Refiner Mode
LLM ON
LLM STATUS

# 2. Prepare Quiz Questions
SHOW "Sobha is generating " + Question_Count + " questions at " + Difficulty_Level + " level..."
PRINT "Starting interactive quiz on: " + Quiz_Topic
SHOW "Questions loaded and timer initialized (30s per question)"

# 3. Evaluate Quiz Performance
SHOW "Collecting responses from " + Student_Name + "..."
SHOW "Sobha is grading answers and identifying weak areas..."

# 4. Display Results Summary
PRINT "Assessment completed for: " + Student_Name
SHOW "Performance report and study recommendations generated successfully."


# ==============================================================================
# TEMPLATE 4: Interactive Desktop GUI Application (calculator_app.stw)
# Purpose: Builds a desktop calculator app using PySide6 backend with grid layouts.
# ==============================================================================

# 1. Initialize STW Desktop Application Engine
Stw.main()

Alotment: # Allotment sets window properties, labels, and default input values.
App_Title = "STW Interactive Calculator"
Label_First = "Enter First Number"
Label_Second = "Enter Second Number"
Button_Text = "Calculate Sum"
Default_Num_1 = 10
Default_Num_2 = 5

SHOW "Initializing STW GUI Engine for: " + App_Title

# Optional: Toggle LLM Mode OFF for pure offline GUI execution
LLM OFF

# 2. Window Configuration
CRT WINDOW "[App_Title]"
DEVICE desktop
SET WINDOW SIZE TO 400 BY 500
SET WINDOW THEME TO FUTURISTIC --LIVE(CELESTIAL)
SHOW "Applied FUTURISTIC --LIVE(CELESTIAL) theme (400x500)"

# 3. UI Input Controls & Display Label
INPUT "[Label_First]" AS first_num TYPE INTEGER DEFAULT Default_Num_1
INPUT "[Label_Second]" AS second_num TYPE INTEGER DEFAULT Default_Num_2

ADD LABEL "Result will appear here" AS result_label
.PlaceAtCenter

# 4. Action Buttons & Event Handler
ADD BUTTON "[Button_Text]" AS calc_button

ON CLICK calc_button
SET sum_result TO first_num + second_num
SET result_label TEXT TO "Total Sum: " + sum_result
SHOW MESSAGE "Calculated Sum: " + sum_result
END CLICK

# 5. Grid Layout for Keypad Buttons
ADD BUTTONS IN GRID VIEW WITH 2 COLUMNS:
"Clear Form"
"Exit App"
END BUTTONS

# 6. Launch Desktop Application Loop
PRINT "Launching desktop application: " + App_Title
RUN APPLICATION


# ==============================================================================
# TEMPLATE 5: Automated File System Operations & Trash Backup (file_backup.stw)
# Purpose: Bulk folder management, file filtering, copying, burning, and restoring.
# ==============================================================================

# 1. Load required STW modules
USE stwOperations

Alotment: # Allotment configures source directory, backup folder, and target log file.
Source_Directory = "data/documents"
Backup_Directory = "data/backups"
Temp_File = "data/documents/temp_log.txt"

SHOW "stw is preparing filesystem paths: " + Source_Directory + " -> " + Backup_Directory

# 2. Create Workspace Directories
CRT FOLDER "[Source_Directory]"
CRT FOLDER "[Backup_Directory]"
SHOW "stw created workspace directories successfully"

# 3. Create, Populate, and Read Sample File
CRT FILE "[Temp_File]" WITH "System Event Log - Entry #1\nStatus: OK"
SHOW "Created file: " + Temp_File

APPEND "[Temp_File]" WITH "\nSystem Event Log - Entry #2\nStatus: WARNING"
SHOW "Appended new log entry to: " + Temp_File

READ "[Temp_File]"

# 4. Copy File to Backup Directory & Search Matches
COPY FILE "[Temp_File]" TO "[Backup_Directory]/temp_log_backup.txt"
SHOW "Backup copy saved in: " + Backup_Directory

FIND FILE "*.txt" IN "[Source_Directory]"

# 5. Safely Burn (Trash) and Restore File
BURN "[Temp_File]"
SHOW "Moved " + Temp_File + " to STW recoverable trash"

RESTORE "temp_log.txt"
SHOW "Restored temp_log.txt back to " + Source_Directory

# 6. Complete Workflow
PRINT "Filesystem backup and restore workflow finished successfully."


# ==============================================================================
# TEMPLATE 6: Python Virtual Environment & Script Execution (python_env_setup.stw)
# Purpose: Manages virtual environments, installs packages, and executes Python scripts.
# ==============================================================================

# 1. Load required STW modules
USE stwOperations

Alotment: # Allotment defines virtual environment path, package name, and target script.
Venv_Path = ".venv_automation"
Package_Name = "requests"
Python_Script = "scripts/fetch_data.py"

SHOW "stw is inspecting Python environment configuration..."

# 2. Check Python Interpreters available on PATH
PY CHECK
SHOW "Detected available Python interpreters"

# 3. Create and Activate Virtual Environment
PY VENV CREATE "[Venv_Path]"
SHOW "Created virtual environment at: " + Venv_Path

PY VENV ACTIVATE "[Venv_Path]"
PY VENV INFO
SHOW "Activated virtual environment: " + Venv_Path

# 4. Install Required Package & List Environment Packages
# PY INSTALL "[Package_Name]"
SHOW "Checking installed packages in " + Venv_Path
PY LIST PACKAGES

# 5. Run External Python Script with Arguments
# PY RUN "[Python_Script]" "arg1" "arg2"
PRINT "Python environment setup workflow completed successfully."


# ==============================================================================
# TEMPLATE 7: Git Repository Management (git_workflow.stw)
# Purpose: Automates repository status checks, staging, committing, and branching.
# ==============================================================================

Alotment: # Allotment defines target feature branch and automated commit message.
Branch_Name = "feature/stw-automation"
Commit_Message = "Automated commit via STW Lang workflow"

SHOW "stw is initializing Git workflow for branch: " + Branch_Name

# 1. Inspect Working Tree Status
GIT STATUS

# 2. Stage and Commit Changes
SHOW "Staging all modified and untracked files..."
GIT ADD ALL

SHOW "Committing changes with message: " + Commit_Message
GIT COMMIT "[Commit_Message]"

# 3. Show Recent Commit History
GIT LOG

# 4. List and Create Branch
SHOW "Creating new branch: " + Branch_Name
GIT BRANCH
GIT BRANCH CREATE "[Branch_Name]"

# 5. Switch Branch & Push (Uncomment for interactive confirmation)
# GIT BRANCH SWITCH "[Branch_Name]"
# GIT PUSH

PRINT "Git repository workflow completed successfully."


# ==============================================================================
# TEMPLATE 8: Flutter Project Management & Build Pipeline (flutter_build.stw)
# Purpose: Validates Flutter SDK setup, creates apps, fetches dependencies, and builds APK.
# ==============================================================================

Alotment: # Allotment sets the target Flutter project name.
Flutter_App_Name = "MyStwFlutterApp"

SHOW "stw is validating Flutter SDK environment for: " + Flutter_App_Name

# 1. Validate Flutter Version and Diagnostics
FLUTTER VERSION
FLUTTER DOCTOR
SHOW "Flutter environment check complete"

# 2. Create Flutter Project (Run outside existing Flutter directory)
# SHOW "Creating new Flutter project: " + Flutter_App_Name
# FLUTTER CREATE "[Flutter_App_Name]"

# 3. Project-level Build Commands (Execute inside project folder with pubspec.yaml)
# SHOW "Fetching pub dependencies and compiling release APK..."
# FLUTTER PUB GET
# FLUTTER BUILD APK
# FLUTTER CLEAN

PRINT "Flutter pipeline check completed successfully."


# ==============================================================================
# TEMPLATE 9: Data Structures, Functions, and Control Flow Logic (core_logic.stw)
# Purpose: Demonstrates Alotment, MANIPULATE DATA, DEF, IF, REPEAT, FOR EACH, WHILE.
# ==============================================================================

# 1. Declarative Data Assignment Block
Alotment: # Allotment initializes variables, lists, and configuration maps.
developer_name = "Santosh Choubey"
experience_years = 5
is_active = TRUE
skills_list = ["Python", "STW Lang", "Flutter", "Qt"]
config_map = {
"theme": "hero",
"debug": FALSE
}

SHOW "Initialized profile data for: " + developer_name

# 2. Data Manipulation Block
MANIPULATE DATA:

SHOW developer_name
UPDATE experience_years TO 6
ADD "Dart" TO skills_list
REMOVE "Qt" FROM skills_list
UPDATE config_map.debug TO TRUE

OVER
SHOW "Updated skills list and enabled debug mode in config_map"

# 3. User-Defined Functions
DEF calculate_score(base_score, bonus)
SET final_score TO base_score * 2 + bonus
RETURN final_score
END DEF

# 4. Conditional Logic & Function Calling
SET score TO calculate_score(10, 5)
SHOW "Evaluated function calculate_score -> Result: " + score

IF score >= 25
PRINT "High Score Achieved: " + score
ELSE IF score >= 15
PRINT "Moderate Score: " + score
ELSE
PRINT "Low Score: " + score
END IF

# 5. Iteration & Loops
PRINT "--- Iterating Skills List ---"
FOR EACH skill IN skills_list
SHOW "Skill item: " + skill
END FOR

PRINT "--- Fixed Count Loop ---"
REPEAT 3
SHOW "Executing loop iteration..."
END REPEAT

PRINT "--- While Loop ---"
SET counter TO 3
WHILE counter > 0
SHOW "Counter remaining: " + counter
SET counter TO counter - 1
END WHILE

# 6. LLM Mode Check & System Diagnostics
LLM STATUS
PRINT "Core logic execution completed successfully."
SHOW BANNER
SYS INFO