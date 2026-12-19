import base64, io, json
from PIL import Image
from core import analyze

HEAD = {"Content-Type": "application/json"}


def _resp(code, body):
    return {"statusCode": code, "headers": HEAD, "body": json.dumps(body)}


def lambda_handler(event, context):
    # CORS is configured on the Function URL, so no CORS headers here.
    if event.get("requestContext", {}).get("http", {}).get("method") == "GET":
        return _resp(200, {"status": "FogSight is running"})
    try:
        body = json.loads(event.get("body") or "{}")
        raw = base64.b64decode(body["image"].split(",")[-1])
        out = analyze(Image.open(io.BytesIO(raw)))
        buf = io.BytesIO()
        out["dehazed"].save(buf, "JPEG", quality=85)
        return _resp(200, {"score": out["score"], "level": out["level"],
                           "advice": out["advice"], "night": out["night"],
                           "dehazed": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()})
    except KeyError:
        return _resp(400, {"error": "Send JSON like {\"image\": \"<base64>\"}"})
    except Exception as e:
        return _resp(400, {"error": "Could not process image: " + str(e)})
