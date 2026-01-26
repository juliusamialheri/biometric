import os
import pickle
from deepface import DeepFace

# Define the directory where facial embedding files will be stored.
# This should match the directory created in the project structure.
EMBEDDINGS_DIR = "patient_embeddings"
os.makedirs(EMBEDDINGS_DIR, exist_ok=True)

# Configuration for the DeepFace model. Using a consistent model and detector
# is crucial for accurate comparisons. 'VGG-Face' is a reliable choice.
FACE_MODEL = 'VGG-Face'
DETECTOR_BACKEND = 'opencv'

def create_embedding(patient_id, base64_img):

    try:
        # DeepFace.represent generates the embedding vector.
        # It can directly handle base64 strings.
        embedding_vector = DeepFace.represent(
            img_path=base64_img,
            model_name=FACE_MODEL,
            detector_backend=DETECTOR_BACKEND,
            enforce_detection=True # Ensure a face is found
        )

        # Serialize and save the embedding vector using pickle.
        # This is more efficient than storing large blobs in the database.
        embedding_path = os.path.join(EMBEDDINGS_DIR, f"patient_{patient_id}.pkl")
        with open(embedding_path, "wb") as f:
            pickle.dump(embedding_vector, f)

        return embedding_path, "Embedding created successfully."

    except ValueError as e:
        # This error is typically raised by DeepFace if no face is detected.
        return None, f"Could not create embedding: {str(e)}. Please ensure the face is clear and visible."
    except Exception as e:
        # Catch any other unexpected errors during the process.
        return None, f"An unexpected error occurred during embedding creation: {str(e)}"

def verify_face(image_data, patient_embedding_path):

    if not os.path.exists(patient_embedding_path):
        return None

    try:
        # DeepFace.verify can compare a live image against a pre-computed embedding.
        # We set enforce_detection=False for the second 'image' because it's already an embedding vector.
        result = DeepFace.verify(
            img1_path=image_data,
            img2_path=patient_embedding_path,
            model_name=FACE_MODEL,
            detector_backend=DETECTOR_BACKEND,
            enforce_detection=False # img2 is a vector, not an image
        )
        return result
    except ValueError:
        # This error occurs if no face is detected in the live image_data.
        return {'verified': False, 'reason': 'No face detected in the live image.'}


def find_matching_patient(image_data, all_patients):

    try:
        # First, ensure a face is present in the live image by trying to represent it.
        # This avoids running unnecessary comparisons if the input is invalid.
        live_embedding = DeepFace.represent(
            img_path=image_data,
            model_name=FACE_MODEL,
            detector_backend=DETECTOR_BACKEND,
            enforce_detection=True
        )

        for patient in all_patients:
            embedding_path = patient['face_embedding_path']
            if not os.path.exists(embedding_path):
                continue # Skip if the embedding file is missing

            # Compare the live embedding against each stored embedding.
            # This is faster than calling verify with the raw image each time.
            result = DeepFace.verify(
                img1_path=live_embedding,
                img2_path=embedding_path,
                model_name=FACE_MODEL,
                enforce_detection=False # Both inputs are vectors/paths
            )

            if result.get('verified'):
                return patient, f"Match found: {patient['name']}"

        # If the loop completes without finding a match.
        return None, "No matching patient found in the database."

    except ValueError:
        # This error is raised by DeepFace.represent if no face is detected.
        return None, "Verification failed: No face detected in the camera feed."
    except Exception as e:
        return None, f"An unexpected error occurred during verification: {str(e)}"