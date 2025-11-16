# Face Verification API (FastAPI + FaceNet + MTCNN)

This project provides a **single-file FastAPI service** for face verification using:

* **MTCNN** for face detection
* **InceptionResnetV1 (FaceNet)** for embedding extraction
* **Cosine similarity** for face verification

The API accepts **two images**, detects faces, extracts embeddings, computes similarity, and returns whether they belong to the **same person** or **different people**.

---

## Features

* Face detection with bounding boxes
* Face alignment via MTCNN
* 512‑dimensional FaceNet embeddings
* Cosine similarity scoring
* "same person" / "different person" decision
* Handles multiple faces per image (selects best matching pair)
* **No training required** — uses pre-trained FaceNet model

---

## Installation

Install dependencies:

```bash
pip install fastapi uvicorn facenet-pytorch torch torchvision pillow numpy
```

---

## Running the API

Start the server:

```bash
uvicorn face_verification_fastapi:app --reload --host 0.0.0.0 --port 8000
```

---

## API Endpoints

### **POST /verify** — Face Verification

**Content-Type:** multipart/form-data

#### Required fields

| Field     | Type             | Description       |
| --------- | ---------------- | ----------------- |
| image1    | file             | First face image  |
| image2    | file             | Second face image |
| threshold | float (optional) | Default = 0.6     |

---

### Example Request

```bash
curl -X POST "http://localhost:8000/verify" \
  -F "image1=@face1.jpg" \
  -F "image2=@face2.jpg" \
  -F "threshold=0.6"
```

### Example Response

```json
{
  "result": "same person",
  "similarity_score": 0.78,
  "threshold_used": 0.6,
  "best_pair": { "image1_index": 0, "image2_index": 0 },
  "faces_detected": { "image1": 1, "image2": 1 },
  "bounding_boxes": {
    "image1": [[120.4, 45.6, 220.5, 165.3]],
    "image2": [[130.1, 50.4, 215.7, 160.2]]
  }
}
```

---

## Notes

* Automatically uses **CPU or GPU** if available.
* Supports multiple faces per image; selects the best matching pair.
* Threshold recommended range: **0.5 – 0.8**.

---

## License

Open-source and free for personal or research purposes.
