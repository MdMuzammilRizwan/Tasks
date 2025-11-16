from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse
from typing import List, Optional, Tuple, Dict, Any
import io
from PIL import Image
import numpy as np
import torch
from facenet_pytorch import MTCNN, InceptionResnetV1
import time

app = FastAPI(title="Face Verification Service")

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

mtcnn = MTCNN(keep_all=True, device=device)
resnet = InceptionResnetV1(pretrained='vggface2').eval().to(device)


def read_imagefile(file: UploadFile) -> Image.Image:
    contents = file.file.read()
    try:
        img = Image.open(io.BytesIO(contents)).convert('RGB')
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image file: {e}")
    finally:
        file.file.close()
    return img


def detect_faces_and_boxes(img: Image.Image) -> Tuple[List[torch.Tensor], List[List[float]]]:
    boxes, probs = mtcnn.detect(img)
 
    faces = mtcnn(img)

    face_tensors: List[torch.Tensor] = []
    boxes_list: List[List[float]] = []

    if boxes is None:
        return face_tensors, boxes_list

   
    faces_list: List[torch.Tensor] = []
    if faces is None:
        faces_list = []
    elif isinstance(faces, torch.Tensor):
       
        if faces.dim() == 3:
            faces_list = [faces]
        elif faces.dim() == 4:
            faces_list = [faces[i] for i in range(faces.shape[0])]
        else:
         
            faces_list = []
    else:
     
        faces_list = list(faces)

   
    if len(faces_list) == 0:
        for b in boxes:
            x1, y1, x2, y2 = [int(max(0, coord)) for coord in b]
            crop = img.crop((x1, y1, x2, y2)).resize((160, 160))
            t = torch.tensor(np.array(crop)).permute(2, 0, 1).float()
            t = (t - 127.5) / 128.0
            face_tensors.append(t)
            boxes_list.append([float(x1), float(y1), float(x2), float(y2)])
        return face_tensors, boxes_list

  
    for idx, f in enumerate(faces_list):
        if f.dim() == 4:
            f = f.squeeze(0)
        face_tensors.append(f)
        b = boxes[idx]
        boxes_list.append([float(b[0]), float(b[1]), float(b[2]), float(b[3])])

    return face_tensors, boxes_list

    if faces is None:
        for b in boxes:
            x1, y1, x2, y2 = [int(max(0, coord)) for coord in b]
            crop = img.crop((x1, y1, x2, y2)).resize((160, 160))
            t = torch.tensor(np.array(crop)).permute(2,0,1).float()
            t = (t - 127.5) / 128.0
            face_tensors.append(t)
            boxes_list.append([float(x1), float(y1), float(x2), float(y2)])
        return face_tensors, boxes_list


    if isinstance(faces, torch.Tensor):
        faces_list = [faces]
    else:
        faces_list = list(faces)

    for idx, f in enumerate(faces_list):
        
        face_tensors.append(f)
        b = boxes[idx]
        boxes_list.append([float(b[0]), float(b[1]), float(b[2]), float(b[3])])

    return face_tensors, boxes_list


def embeddings_from_tensors(tensors: List[torch.Tensor]) -> np.ndarray:
    if len(tensors) == 0:
        return np.zeros((0, 512), dtype=float)
    with torch.no_grad():
        stack = torch.stack(tensors).to(device)
        emb = resnet(stack)
        emb = emb.cpu().numpy()
       
        norms = np.linalg.norm(emb, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        emb = emb / norms
    return emb


def cosine_similarity_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if a.size == 0 or b.size == 0:
        return np.zeros((a.shape[0], b.shape[0]))
    return np.dot(a, b.T)


@app.post('/verify')
async def verify(
    image1: UploadFile = File(...),
    image2: UploadFile = File(...),
    threshold: Optional[float] = Form(0.6)
) -> Any:
    start = time.time()

    img1 = read_imagefile(image1)
    img2 = read_imagefile(image2)

    faces1, boxes1 = detect_faces_and_boxes(img1)
    faces2, boxes2 = detect_faces_and_boxes(img2)

    emb1 = embeddings_from_tensors(faces1)
    emb2 = embeddings_from_tensors(faces2)

    sim_matrix = cosine_similarity_matrix(emb1, emb2)  # shape (n1, n2)

    if emb1.shape[0] == 0 and emb2.shape[0] == 0:
        raise HTTPException(status_code=400, detail='No faces detected in either image')
    if emb1.shape[0] == 0:
        raise HTTPException(status_code=400, detail='No face detected in image1')
    if emb2.shape[0] == 0:
        raise HTTPException(status_code=400, detail='No face detected in image2')

    n1, n2 = sim_matrix.shape
    best_score = float(sim_matrix.max())
    best_idx = np.unravel_index(sim_matrix.argmax(), sim_matrix.shape)
    img1_idx, img2_idx = int(best_idx[0]), int(best_idx[1])

    result = 'same person' if best_score >= float(threshold) else 'different person'

    elapsed = time.time() - start

    response = {
        'result': result,
        'similarity_score': float(best_score),
        'threshold_used': float(threshold),
        'best_pair': {'image1_index': img1_idx, 'image2_index': img2_idx},
        'faces_detected': {'image1': len(faces1), 'image2': len(faces2)},
        'bounding_boxes': {'image1': boxes1, 'image2': boxes2},
        'timing': {'elapsed_seconds': elapsed}
    }

    return JSONResponse(content=response)


@app.get('/')
async def root():
    return {"message": "Face Verification Service is running."}
