SHORT DESCRIPTION
FogSight tells you if the road ahead is safe to drive in winter fog. Upload a photo and get a 0 to 100 fog score, a plain verdict (drive normally, leave with care, or wait) and a dehazed view of your photo.

PROBLEM
Winter fog on Indian roads changes every few minutes and every few kilometres, but weather apps only give a regional label. People still decide whether to leave based on a guess. FogSight answers the question for the road in front of you, from one photo.

THE BUILD
A web page hosted on AWS Amplify sends the photo to an AWS Lambda function through a Function URL. The function estimates fog density with the dark channel prior, refines it with a guided filter, scores the road region of the image, and returns the score, a verdict and a dehazed image. It is written in numpy and Pillow only, so the Lambda package is about 24 MB. During testing we fixed sky being read as fog, colour artefacts in dense fog, black output on night photos, and the Lambda size limit.

WHERE AWS FITS
AWS Lambda runs the analysis. A Lambda Function URL (with CORS) is the public API. AWS Amplify hosts the page. Nothing runs when nobody uses it.

AI TOOLS USED
Claude (Anthropic), as a coding and debugging assistant.
