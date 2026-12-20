

import json
import io
import csv
import uuid

from flask import (
    Flask,
    request,
    render_template_string,
    send_file,
    abort
)

app = Flask(__name__)

# Stores generated csv files temporarily in memory
processed_files = {}

def get_all_umas(race_data: dict):
    out_dict = {}

    for uma in race_data["raceHorse"]:
        if uma["trainedCharaData"] is None: continue
        if uma["responseHorseData"]["owner_trainer_name"] != "":
            trainer_name = uma["responseHorseData"]["owner_trainer_name"].strip()
        else:
            trainer_name = uma["responseHorseData"]["trainer_name"].strip()
        style_arr = ["", "Front", "Pace", "Late", "End"]
        uma_table_name = f"{uma['charaName']} ({trainer_name}) - {style_arr[uma['responseHorseData']['running_style']]}, {uma['trainedCharaData']['rankScore']}"
        out_dict.update({uma_table_name: uma["finishOrder"] + 1})

    return out_dict

def process_json_files(files):
    all_rows = []

    for file in files:
        if not file.filename.lower().endswith(".json"):
            raise ValueError(f"{file.filename} is not a .json file.")
        try:
            data = json.load(file.stream)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid json in {file.filename}: {e}") from e

        if isinstance(data, list):
            records = data
        else:
            records = [data]

        for record in records:
            all_rows.append(get_all_umas(record))

    if not all_rows:
        raise ValueError("No data found within the uploaded files.")

    columns = sorted(list(dict.fromkeys(
        key
        for row in all_rows
        for key in row.keys()
    )))

    # Generate csv in memory
    output = io.StringIO()

    writer = csv.DictWriter(
        output,
        delimiter="\t",
        fieldnames=columns,
        extrasaction="ignore"
    )

    writer.writeheader()
    writer.writerows(all_rows)

    return output.getvalue()


HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Uma Data Extractor</title>

    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f5f7;
            margin: 0;
            padding: 40px;
        }

        .container {
            max-width: 1000px;
            margin: auto;
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        }

        h1 {
            margin-top: 0;
        }

        .upload-area {
            padding: 25px;
            border: 2px dashed #aaa;
            border-radius: 8px;
            text-align: center;
            margin-bottom: 20px;
        }

        button, .download-button {
            background: #2563eb;
            color: white;
            border: none;
            padding: 12px 20px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            text-decoration: none;
            display: inline-block;
        }

        button:hover, .download-button:hover {
            background: #1d4ed8;
        }

        .actions {
            display: flex;
            gap: 10px;
            margin: 15px 0;
            flex-wrap: wrap;
        }

        textarea {
            width: 100%;
            height: 400px;
            box-sizing: border-box;
            font-family: monospace;
            font-size: 13px;
            padding: 15px;
            border: 1px solid #ccc;
            border-radius: 6px;
            white-space: pre;
            resize: vertical;
        }

        .error {
            color: #b91c1c;
            background: #fee2e2;
            padding: 12px;
            border-radius: 6px;
            margin-bottom: 20px;
        }

        .success {
            color: #166534;
            background: #dcfce7;
            padding: 12px;
            border-radius: 6px;
            margin-bottom: 20px;
        }

        .muted {
            color: #666;
            font-size: 13px;
        }
        
        
        #dropZone {
            cursor: pointer;
            transition: background 0.2s, border-color 0.2s;
            min-height: 150px;
        }

        #dropZone.drag-over {
            background: #eff6ff;
            border-color: #2563eb;
            border-style: solid;
        }

        #fileList {
            margin-top: 15px;
            text-align: left;
        }

        .file-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #f1f5f9;
            padding: 10px;
            margin-top: 8px;
            border-radius: 5px;
            font-size: 14px;
        }

        .remove-file {
            background: #dc2626;
            padding: 5px 10px;
            font-size: 12px;
        }
    </style>
</head>

<body>

<div class="container">

    <h1>Uma Data Extractor</h1>

    <p>
        Upload one or more horseACT JSON files and 
        convert them into a single CSV file.
    </p>

    {% if error %}
        <div class="error">{{ error }}</div>
    {% endif %}


    <form method="POST" enctype="multipart/form-data">

        <div class="upload-area" id="dropZone">

            <input
                type="file"
                id="fileInput"
                name="json_files"
                accept=".json,application/json"
                multiple
                hidden
            >

            <div id="uploadPrompt">
                <p style="font-size: 32px; margin: 0;">📁</p>

                <h3>Drag & Drop JSON Files Here</h3>

                <p>or click to browse your files</p>

                <p class="muted">
                    Multiple JSON files supported
                </p>
            </div>

            <div id="fileList"></div>

        </div>

        <button type="submit">
            Process JSON Files
        </button>

    </form>


    {% if csv_data is not none %}

        <hr>

        <h2>Generated CSV</h2>

        <div class="success">
            Successfully processed {{ row_count }} records.
        </div>

        <div class="actions">

            <a
                class="download-button"
                href="/download/{{ file_id }}"
            >
                Download CSV
            </a>

            <button
                type="button"
                onclick="copyCSV()"
            >
                Copy CSV
            </button>

        </div>

        <textarea
            id="csvOutput"
            readonly
        >{{ csv_data }}</textarea>

        <p class="muted" id="copyStatus"></p>

    {% endif %}

</div>

<script>

function copyCSV() {

    const csvText = document.getElementById("csvOutput").value;
    const status = document.getElementById("copyStatus");

    navigator.clipboard.writeText(csvText)
        .then(() => {
            status.textContent = "CSV copied to clipboard!";
        })
        .catch(() => {
            const textarea = document.getElementById("csvOutput");
            textarea.select();

            const successful = document.execCommand("copy");

            status.textContent = successful
                ? "CSV copied to clipboard!"
                : "Unable to copy CSV.";
        });

}



const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const fileList = document.getElementById("fileList");

let selectedFiles = [];


// Open file browser when upload area is clicked
dropZone.addEventListener("click", (event) => {

    if (event.target.classList.contains("remove-file")) {
        return;
    }

    fileInput.click();

});


// Handle files selected through browser
fileInput.addEventListener("change", () => {

    addFiles(Array.from(fileInput.files));

});


// Prevent browser default drag behavior
["dragenter", "dragover", "dragleave", "drop"].forEach(eventName => {

    dropZone.addEventListener(eventName, event => {
        event.preventDefault();
        event.stopPropagation();
    });

});


// Highlight upload area while dragging
["dragenter", "dragover"].forEach(eventName => {

    dropZone.addEventListener(eventName, () => {
        dropZone.classList.add("drag-over");
    });

});


// Remove highlight
["dragleave", "drop"].forEach(eventName => {

    dropZone.addEventListener(eventName, () => {
        dropZone.classList.remove("drag-over");
    });

});


// Handle dropped files
dropZone.addEventListener("drop", event => {

    const files = Array.from(event.dataTransfer.files);

    addFiles(files);

});


// Add files to selection
function addFiles(files) {

    const jsonFiles = files.filter(file =>
        file.name.toLowerCase().endsWith(".json")
    );

    const invalidCount = files.length - jsonFiles.length;

    jsonFiles.forEach(file => {

        // Avoid duplicate filenames
        const alreadyAdded = selectedFiles.some(
            existing => existing.name === file.name &&
                        existing.size === file.size &&
                        existing.lastModified === file.lastModified
        );

        if (!alreadyAdded) {
            selectedFiles.push(file);
        }

    });

    if (invalidCount > 0) {
        alert(invalidCount + " non-JSON file(s) were ignored.");
    }

    updateFileList();

}


// Display selected files
function updateFileList() {

    fileList.innerHTML = "";

    if (selectedFiles.length === 0) {
        fileList.innerHTML =
            '<p class="muted">No files selected</p>';
    }

    selectedFiles.forEach((file, index) => {

        const item = document.createElement("div");
        item.className = "file-item";

        const name = document.createElement("span");
        name.textContent = "📄 " + file.name;

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "remove-file";
        removeButton.textContent = "Remove";

        removeButton.addEventListener("click", event => {

            event.stopPropagation();

            selectedFiles.splice(index, 1);

            updateFileList();

        });

        item.appendChild(name);
        item.appendChild(removeButton);

        fileList.appendChild(item);

    });

    // Keep the actual form input synchronized
    const transfer = new DataTransfer();

    selectedFiles.forEach(file => {
        transfer.items.add(file);
    });

    fileInput.files = transfer.files;

}


// Initialize empty state
updateFileList();


</script>

</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    error = None
    csv_data = None
    file_id = None
    row_count = 0
    
    if request.method == "POST":
        files = request.files.getlist("json_files")
        files = [file for file in files if file.filename]
        
        if not files:
            error = "Please select at least one .json file."
            
        else:
            try:
                csv_data = process_json_files(files)
                
                row_count = max(
                    len(csv_data.splitlines()) - 1,
                    0
                )
                
                file_id = str(uuid.uuid4())
                
                processed_files[file_id] = csv_data
            except ValueError as e:
                error = str(e)
        
        return render_template_string(
            HTML,
            error=error,
            csv_data=csv_data,
            file_id=file_id,
            row_count=row_count
        )
    
    return render_template_string(
        HTML,
        error=None,
        csv_data=None,
        file_id=None,
        row_count=0
    )

@app.route("/download/<file_id>")
def download(file_id):
    csv_data = processed_files.get(file_id)
    
    if csv_data is None:
        abort(404)
        
    csv_bytes = io.BytesIO(
        csv_data.encode("utf-8-sig")
    )
    
    return send_file(
        csv_bytes,
        mimetype="text/csv",
        as_attachment=True,
        download_name="output.csv"
    )



if __name__ == "__main__":

    from waitress import serve

    # print("Starting JSON to CSV Converter...")
    print("Open http://127.0.0.1:5000 in your browser.")

    serve(
        app,
        host="127.0.0.1",
        port=5000
    )
