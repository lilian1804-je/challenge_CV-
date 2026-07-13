import os
import uuid
import json
import csv
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from cv_reader import extract_text, extract_keywords, detect_profile_level
from job_search import run_search
from profile_analyzer import analyze_profile

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('results', exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/analyze', methods=['POST'])
def analyze():
    if 'cv_file' not in request.files:
        return jsonify({'error': 'Aucun fichier fourni'}), 400
    
    file = request.files['cv_file']
    secteurs_str = request.form.get('secteurs', '')

    if file.filename == '':
        return jsonify({'error': 'Aucun fichier sélectionné'}), 400
    
    if not secteurs_str.strip():
         return jsonify({'error': 'Veuillez renseigner un secteur'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)

        secteurs = [s.strip() for s in secteurs_str.split(",") if s.strip()]

        try:
            cv_text = extract_text(filepath)
            extra_keywords = extract_keywords(cv_text)
            profile_level = detect_profile_level(cv_text)

            analysis = analyze_profile(secteurs, extra_keywords, profile_level)
            
            # Clean up uploaded file since this is just analysis
            os.remove(filepath)

            return jsonify({
                'success': True,
                'analysis': analysis
            })

        except Exception as e:
            return jsonify({'error': str(e)}), 500

    return jsonify({'error': 'Type de fichier non autorisé (.pdf, .docx, .txt)'}), 400

@app.route('/api/search', methods=['POST'])
def search_jobs():
    if 'cv_file' not in request.files:
        return jsonify({'error': 'Aucun fichier fourni'}), 400
    
    file = request.files['cv_file']
    secteurs_str = request.form.get('secteurs', '')

    if file.filename == '':
        return jsonify({'error': 'Aucun fichier sélectionné'}), 400
    
    if not secteurs_str.strip():
         return jsonify({'error': 'Veuillez renseigner un secteur'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Unique filename to avoid collisions
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)

        secteurs = [s.strip() for s in secteurs_str.split(",") if s.strip()]

        try:
            cv_text = extract_text(filepath)
            extra_keywords = extract_keywords(cv_text)
            profile_level = detect_profile_level(cv_text)

            results = run_search(
                secteurs,
                extra_keywords=extra_keywords,
                profile_level=profile_level,
                max_results_per_query=8,
            )

            # Save to CSV
            result_filename = f"resultats_{uuid.uuid4().hex[:8]}.csv"
            result_path = os.path.join('results', result_filename)
            save_results(results, result_path)
            
            # Clean up uploaded file
            os.remove(filepath)

            return jsonify({
                'success': True,
                'message': f'{len(results)} résultats trouvés',
                'download_url': f'/api/download/{result_filename}'
            })

        except Exception as e:
            return jsonify({'error': str(e)}), 500

    return jsonify({'error': 'Type de fichier non autorisé (.pdf, .docx, .txt)'}), 400

@app.route('/api/download/<filename>')
def download_file(filename):
    return send_file(os.path.join('results', filename), as_attachment=True)


def save_results(results, output_path):
    fieldnames = ["type", "title", "entreprise", "snippet", "url", "query"]
    renamed = [
        {
            "type": r.get("type", ""),
            "title": r.get("title", ""),
            "entreprise": r.get("entreprise", ""),
            "snippet": r.get("snippet", ""),
            "url": r.get("url", ""),
            "query": r.get("query", ""),
        }
        for r in results
    ]
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in renamed:
            writer.writerow(r)

if __name__ == '__main__':
    app.run(debug=True, port=5001)
