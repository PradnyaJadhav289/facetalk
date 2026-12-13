
import cv2

print("OpenCV version:", cv2.__version__)
print("Checking webcam...")

for camera_index in [0, 1, 2]:

    print(f"\nTrying camera index: {camera_index}")

    camera = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)

    if not camera.isOpened():
        print("Camera could not be opened.")
        camera.release()
        continue

    print("Camera opened successfully!")

    success, frame = camera.read()

    if success:
        print("Frame captured successfully!")
        print("Frame dimensions:", frame.shape)

        cv2.imshow("FaceType Webcam Test", frame)

        print("Press Q to close the webcam window.")

        while True:
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    else:
        print("Camera opened, but frame capture failed.")

    camera.release()
    cv2.destroyAllWindows()

cv2.destroyAllWindows()

print("\nWebcam diagnostic completed.")
