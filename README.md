# FogSight

**Take a photo of the road ahead. Get a fog score, a "safe to leave?" answer, and a clearer view.**

Built for Winter Hacks 2026 (WeMakeDevs x AWS Builder Center).

**Live app:** https://fogsight.amplify.app

## The problem

Every winter, dense fog covers roads across North India. Commuters and drivers have to decide
before they leave: is it safe to go now, or should I wait? Weather apps give a regional
"fog" label, but that tells you little about the road in front of *you* right now.

FogSight looks at one photo of your road and answers that question in a few seconds.

## What it does

1. You take or upload a photo of the road ahead.
2. FogSight scores how dense the fog is, from 0 to 100.
3. It gives a plain verdict: **Low** (drive normally), **Moderate** (leave with care, low beams on, add time) or **Dense** (wait if you can).
4. It shows a dehazed version of your photo so you can see what the fog is hiding.

## How it works on AWS

```
 Browser (phone or laptop)
        |
        |  static page
        v
 AWS Amplify  ------------------------------+
        |                                    |
        |  POST photo (JSON, base64)         |
        v                                    |
 AWS Lambda Function URL  (CORS enabled)     |
        |                                    |
        v                                    |
 Lambda function (Python 3.12, x86_64)       |
   - dark channel prior dehazing             |
   - guided filter refinement                |
   - fog score from the road region          |
        |                                    |
        +---- JSON: score, level, advice, dehazed image
```

| AWS service | What it does here |
|---|---|
| **AWS Lambda** | Runs the image analysis. One function, 1024 MB, 30 s timeout. |
| **Lambda Function URL** | The public HTTPS endpoint the page calls. CORS is configured on it. |
| **AWS Amplify** | Hosts the web page. |

No server to manage, and nothing runs unless someone uploads a photo.

## The method

FogSight uses classic computer vision, not a trained model:

- **Dark channel prior** (He et al., 2009). In a clear outdoor scene, most small patches contain at least one very dark pixel. Fog lifts those dark pixels, so the "dark channel" brightness is a good fog signal.
- **Transmission and atmospheric light** are estimated from the dark channel, then refined with a **guided filter** to keep edges sharp.
- The image is recovered with the standard haze model `I = J·t + A·(1 − t)`.
- The code is written with numpy and Pillow only, so the Lambda package stays small (about 24 MB zipped).

### Problems we found and fixed while building

- **Sky read as fog.** The first version averaged the dark channel over the whole frame, so a pale grey sky on a clear day scored 40/100. The score now uses the road band only (the middle of the image), and a clear road scores in the 10s and 20s.
- **Colour blocks in the dehazed sky.** Where fog is dense, the transmission estimate hits zero and the recovery amplifies noise. Clamping the transmission at 0.4 removed the rainbow patches.
- **Night photos went black.** Dehazing darkens an image, and dim scenes had nothing left. The output now gets a brightness lift when it loses most of its exposure, and night scenes get a note that streetlight glare makes the score rougher.
- **Lambda size limit.** The first version used OpenCV (65 MB zipped, over the console's 50 MB upload limit). We rewrote it in numpy and Pillow, which gave identical scores on our test set.

## Limits (being honest)

- It estimates fog from a single photo. It is **not a certified safety tool**. If you can't see well, don't drive.
- It was tuned and checked on a small set of about a dozen road photos. It can be wrong on unusual scenes, for example a big white truck filling the frame.
- Night scores are rougher, because streetlights and headlights glow in fog.
- The score is a heuristic, not a measured visibility distance in metres.

## Repo layout

```
index.html                  the web page (calls the Lambda Function URL)
backend/core.py             fog score and dehazing
backend/lambda_function.py  Lambda handler
notebooks/                  the Colab notebooks used to build and tune the method
```

## Run it yourself

**Backend:** package `backend/` together with `numpy` and `Pillow` built for Linux x86_64 and Python 3.12,
upload the zip to a Lambda function (handler `lambda_function.lambda_handler`), then create a Function URL with CORS enabled.

**Frontend:** set `API_URL` near the bottom of `index.html` to your Function URL and open the file, or deploy it on Amplify.

## Built with AI tools

Claude (Anthropic) was used as a coding and debugging assistant during the hackathon, including for the
Lambda packaging and the page layout. The project idea, the testing on real road photos and the AWS setup and deployment were done by me.

## Credits

- K. He, J. Sun, X. Tang, "Single Image Haze Removal Using Dark Channel Prior", CVPR 2009.
- Test photos were found online for evaluation only and are not included in this repository.
