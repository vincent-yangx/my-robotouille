"""
This module contains a helper to save rendered frames used as mock VLM input
to disk, for debugging purposes only.
"""
import os
import cv2

def _sanitize_environment_name(environment_name):
    """Sanitizes an environment name for safe use in a filename.

    Environment names may contain path separators, e.g.
    "asynchronous/0_cheese_chicken_sandwich", which are replaced with "_".

    Parameters:
        environment_name (str):
            The environment name to sanitize.

    Returns:
        sanitized (str):
            The sanitized environment name.
    """
    return environment_name.replace("/", "_").replace("\\", "_")

def save_vlm_frame(image, output_dir, environment_name, seed, step):
    """Saves a single rendered frame to disk for VLM debugging.

    Parameters:
        image (Optional[np.ndarray]):
            The rendered RGB frame to save, or None if unavailable.
        output_dir (str):
            The directory to save the frame to. Created if it does not exist.
        environment_name (str):
            The name of the environment, included in the filename.
        seed (Optional[int]):
            The seed of the environment, included in the filename.
        step (int):
            The step index, included in the filename.

    Returns:
        saved_path (Optional[str]):
            The path the frame was saved to, or None if the image was
            unavailable or the write failed.
    """
    if image is None:
        return None

    os.makedirs(output_dir, exist_ok=True)

    sanitized_environment_name = _sanitize_environment_name(environment_name)
    seed_str = "none" if seed is None else str(seed)
    filename = f"{sanitized_environment_name}_seed{seed_str}_step{step}.png"
    filepath = os.path.join(output_dir, filename)

    bgr_image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    success = cv2.imwrite(filepath, bgr_image)

    return filepath if success else None
