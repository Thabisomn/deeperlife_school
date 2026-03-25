@ai_bp.route('/ai/atrisk/<int:student_id>', methods=['GET'])
@jwt_required()
def at_risk(student_id):
    term = request.args.get('term', 'Term 1')
    threshold = request.args.get('threshold', 50, type=float)  # score < threshold = at risk
    try:
        pred = predict_student_performance(student_id, term)
        if pred is None:
            return jsonify({"error": "No data for student"}), 404
        at_risk = pred < threshold
        return jsonify({
            "student_id": student_id,
            "term": term,
            "predicted_score": round(pred, 2),
            "at_risk": at_risk,
            "threshold": threshold
        }), 200
    except FileNotFoundError:
        return jsonify({"error": "Model not trained yet. Call /ai/train first."}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500
