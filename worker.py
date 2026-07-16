import io
from openai import OpenAI

openai_client = OpenAI()

# OpenAI TTS only accepts these preset voices - anything else falls back to a default
VALID_TTS_VOICES = {
	'alloy', 'ash', 'ballad', 'coral', 'echo', 'fable',
	'onyx', 'nova', 'sage', 'shimmer', 'verse', 'marin', 'cedar',
}


def speech_to_text(audio_binary):
	# Wrap the raw audio bytes in a file-like object so the OpenAI SDK can send it
	# as a multipart upload. The .name extension tells the API how to decode it -
	# change this if your front end records in a different format (e.g. .webm).
	audio_file = io.BytesIO(audio_binary)
	# Must match the actual encoding the browser records with (see script.js
	# recordAudio()). If you change the MediaRecorder mimeType on the front end,
	# update this extension to match.
	audio_file.name = 'audio.webm'

	try:
		# Call OpenAI's Whisper speech-to-text model
		transcription = openai_client.audio.transcriptions.create(
			model='whisper-1',
			file=audio_file,
		)
	except Exception as e:
		print('speech to text error:', e)
		return None

	text = transcription.text.strip() if transcription.text else None
	if not text:
		print('speech to text: empty transcription')
		return None

	print('recognised text:', text)
	return text


def text_to_speech(text, voice=""):
	# Map an unrecognised/empty voice (e.g. a leftover Watson voice id) to a default
	if voice not in VALID_TTS_VOICES:
		voice = 'alloy'

	try:
		# Call OpenAI's text-to-speech model
		response = openai_client.audio.speech.create(
			model='gpt-4o-mini-tts',
			voice=voice,
			input=text,
			response_format='wav',
		)
	except Exception as e:
		print('text to speech error:', e)
		return b''

	print('text to speech response received, voice:', voice)
	return response.content


def openai_process_message(user_message):
	# Set the prompt for OpenAI Api
	prompt = "Act like a personal assistant. You can respond to questions, translate sentences, summarize news, and give recommendations. Keep responses concise - 2 to 3 sentences maximum."
	# Call the OpenAI Api to process our prompt
	try:
		openai_response = openai_client.chat.completions.create(
			model="gpt-5-nano",
			messages=[
				{"role": "system", "content": prompt},
				{"role": "user", "content": user_message}
			],
			max_completion_tokens=1000
		)
	except Exception as e:
		print("openai process message error:", e)
		return "Sorry, I'm having trouble responding right now. Please try again in a moment."

	print("openai response:", openai_response)
	# Parse the response to get the response message for our prompt
	response_text = openai_response.choices[0].message.content
	if not response_text:
		# Reasoning models can return an empty string if the token budget is
		# consumed entirely by internal reasoning - fail gracefully rather
		# than crash server.py's downstream .splitlines() call.
		return "Sorry, I didn't quite catch that. Could you rephrase?"

	return response_text
