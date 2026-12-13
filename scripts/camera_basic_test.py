
import cv2
import time

def main():

    print("Starting FaceType camera diagnostic...")

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not cap.isOpened():
        print("ERROR: Cannot open webcam")
        return

    # Lower resolution for testing
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

    # Request MJPG format
    cap.set(
        cv2.CAP_PROP_FOURCC,
        cv2.VideoWriter_fourcc(*"MJPG")
    )

    print("Camera opened successfully")
    print("Resolution:", cap.get(cv2.CAP_PROP_FRAME_WIDTH),
          "x", cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    frame_count = 0
    start_time = time.time()
    last_report = start_time

    while True:

        read_start = time.time()

        ret, frame = cap.read()

        read_time = (time.time() - read_start) * 1000

        if not ret:
            print("Frame capture failed")
            break

        frame_count += 1

        elapsed = time.time() - start_time
        fps = frame_count / elapsed if elapsed > 0 else 0

        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Read: {read_time:.1f} ms",
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

        cv2.imshow("FaceType Diagnostic", frame)

        if time.time() - last_report >= 3:
            print(
                f"FPS: {fps:.1f} | "
                f"Frame read time: {read_time:.1f} ms"
            )
            last_report = time.time()

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

    print("Diagnostic completed")


if __name__ == "__main__":
    main()
