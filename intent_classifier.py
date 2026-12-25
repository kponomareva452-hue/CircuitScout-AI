"""Conservative intent gate. Unknown requests remain eligible for retrieval."""
import re

BUILD = re.compile(r'\b(build|make|design|create|assemble|prototype|construct|develop|diy|using|measure|record|wire|connect)\b', re.I)
INFORMATION = re.compile(r'^(?:please\s+)?(?:explain|define|what (?:is|are|does)|tell me about|who (?:is|was)|how (?:many|much))\b', re.I)
SHOP = re.compile(r'^(?:please\s+)?(?:find|recommend|buy|shop for|where can i buy|i (?:want|need))\b', re.I)
CONSUMER = re.compile(r'\b(?:mouse|keyboard|screen protector|mechanical pencil|flower pot|novel|headphones|shoes|laptop|forecast|restaurant|hotel)\b', re.I)
VAGUE = re.compile(r'^(?:something (?:useful|cool|interesting)(?: for .*)?|(?:i want )?a project(?: but .*| please)?|help me choose something|hello|hi|any ideas)[.!?]*$', re.I)

def classify_intent(text, *, has_named_parts=False):
    text = ' '.join(text.strip().split())
    if not text or VAGUE.fullmatch(text):
        return 'ambiguous'
    if BUILD.search(text):
        return 'project'
    if INFORMATION.search(text):
        return 'unsupported'
    if has_named_parts:
        return 'components'
    if SHOP.search(text) and CONSUMER.search(text):
        return 'unsupported'
    return 'unknown'
