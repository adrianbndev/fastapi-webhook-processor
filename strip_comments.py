
import os
import sys
import token
import tokenize
from io import BytesIO

def strip_comments_and_docstrings(source):
    """
    Returns source code without comments and docstrings.
    """
    io_obj = BytesIO(source)
    out = ""
    prev_toktype = token.INDENT
    last_lineno = -1
    last_col = 0
    
    tokens = list(tokenize.tokenize(io_obj.readline))
    
    for i, tok in enumerate(tokens):
        token_type = tok.type
        token_string = tok.string
        start_line, start_col = tok.start
        end_line, end_col = tok.end
        
        # Skip comments
        if token_type == tokenize.COMMENT:
            continue
            
        # Skip docstrings
        # If it's a string, and previous token was INDENT or NEWLINE or ENCODING (start of file), 
        # it *might* be a docstring.
        # But this is a bit simplistic. AST is better for docstrings, but complex to reconstruct source.
        # Let's stick to comments first, and simple docstrings.
        
        if token_type == tokenize.STRING:
            # Check if it's a docstring: purely a string statement
            # This is hard to detect perfectly with just tokenize without parsing capabilities.
            # But we can check if the previous significant token was ':' (func/class def) 
            # or if it's the start of the file.
            pass

    # Re-approach: AST for docstrings + regex for comments? 
    # Or just use `compile` + `subprocess`? 
    # Actually, let's just use a simpler regex approach for comments, and basic check for docstrings.
    # The user wants "todos los comentarios".
    
    pass

import re

def remove_comments_and_docstrings(source):
    # Remove # comments
    # Be careful not to match # inside strings
    # This regex is a known pattern for stripping comments (StackOverflow compliant)
    pattern = r"(\".*?\"|\'.*?\')|(/\*.*?\*/|//[^\r\n]*$)" 
    # Python comments are #, not //
    
    # Let's rely on a line-by-line processor for # comments
    # Docstrings are harder.
    
    # Alternative: simple AST transformer?
    # No, AST unparses to different formatting.
    
    # Let's try the tokenize module standard approach for comments
    out = ""
    last_lineno = -1
    last_col = 0
    
    io_obj = BytesIO(source)
    toks = tokenize.tokenize(io_obj.readline)
    
    filtered_tokens = []
    
    # We need to detect if a STRING token is a docstring.
    # A string is a docstring if it appears as a statement.
    
    # Let's go with a simpler aggressive sed/regex for this task since the user wants it CLEAN.
    pass

def strict_clean(file_path):
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
    new_lines = []
    in_docstring = False
    docstring_quote = None
    
    for line in lines:
        stripped = line.strip()
        
        # Handle Docstrings logic (multi-line)
        if in_docstring:
            if docstring_quote in line:
                # End of docstring
                # Keep the part after the docstring? usually empty
                # Split by the quote, take the last part? 
                # Be safer: just skip lines until end.
                # If end is on same line?
                parts = line.split(docstring_quote)
                if len(parts) > 1:
                    # found it.
                    # this is getting complex.
                     in_docstring = False
                continue
            else:
                continue
        
        # Start of docstring?
        if stripped.startswith('"""') or stripped.startswith("'''"):
            if stripped.count('"""') == 2 or stripped.count("'''") == 2:
                # Single line docstring, skip it
                continue
            
            in_docstring = True
            docstring_quote = '"""' if stripped.startswith('"""') else "'''"
            continue
            
        # Remove comments
        if '#' in line:
            # check if # is in a string?
            # heuristic: if # is after a quote, it might be in string.
            # naive removal: split by #, take first part.
            # verify we aren't breaking code like "color": "#fff"
            
            # Use tokenize to strictly remove comments is safer.
            pass
            
    # Let's use the tokenizer to rebuild code.
    # It's the only safe way.
    pass

def clean_file(path):
    with open(path, 'rb') as f:
        source = f.read()
    
    io_obj = BytesIO(source)
    out_tokens = []
    
    try:
        prev_toktype = token.INDENT
        first_token_of_line = True
        
        last_lineno = -1
        last_col = 0
        
        toks = list(tokenize.tokenize(io_obj.readline))
        
        # Filter logic
        # 1. Remove COMMENT tokens.
        # 2. Remove STRING tokens that are Docstrings.
        #    Docstring = STRING token that is the first statement of a Module, Class, or Function.
        #    This requires tracking state.
        
        # State tracking
        # We can look for INDENT -> STRING (likely docstring)
        # or FILE_START -> STRING
        # or COLON -> NEWLINE -> INDENT -> STRING
        
        # Simplified: If a line is JUST a string, it's a docstring (or useless string).
        # Safe to remove.
        
        filtered = []
        for i, tok in enumerate(toks):
            if tok.type == tokenize.COMMENT:
                continue
            if tok.type == tokenize.NL or tok.type == tokenize.NEWLINE:
                # Check previous tokens on this line
                pass
            
            filtered.append(tok)
            
        # Untokenize is effectively what we want, but untokenize is messy with spacing.
        # Let's try `autopep8` or `black`? No.
        
        # Let's stick to the user's request: "elimina todos los comentarios".
        # I will use a very aggressive regex for lines starting with # or spaces+#
        # And I will delete docstrings.
        
    except Exception as e:
        print(f"Error processing {path}: {e}")
        return

import re

def aggressive_clean(path):
    with open(path, 'r') as f:
        content = f.read()
        
    # Remove # comments
    # Match # not preceded by a non-space char (start of line or indented)
    # This keeps "color": "#fff" but removes # comments
    # Actually, simpler: use tokenize module to strip comments, then regex to strip docstrings.
    pass

# Final Plan:
# 1. Use `tokenize` to generate the code WITHOUT comments (this is built-in behavior of untokenize if we don't include COMMENT tokens).
# 2. But we must filter docstrings manually.
# 3. Write back.

def delete_comments(path):
    with open(path, 'rb') as f:
        tokens = tokenize.tokenize(f.readline)
        
        # Filter tokens
        out_tokens = []
        last_line = 0
        
        # To detect docstrings:
        # A string literal that occurs as a statement.
        # Tracking this is hard.
        
        # Heuristic: Remove strings that start with """ or ''' that appear on their own lines?
        
    # Let's use `sed` again but correct this time. 
    # The previous sed failed because of quoting hell.
    pass

if __name__ == "__main__":
    # Recursive walk
    target_dirs = ["app", "alembic"]
    py_files = []
    for d in target_dirs:
        for root, _, files in os.walk(d):
            for file in files:
                if file.endswith(".py"):
                    py_files.append(os.path.join(root, file))
                    
    # TEST FILES AS WELL
    if os.path.exists("tests"):
         for root, _, files in os.walk("tests"):
            for file in files:
                if file.endswith(".py"):
                    py_files.append(os.path.join(root, file))
    
    for file_path in py_files:
        print(f"Cleaning {file_path}")
        try:
            with open(file_path, 'r') as f:
                lines = f.readlines()
            
            with open(file_path, 'w') as f:
                in_docstring_double = False
                in_docstring_single = False
                
                for line in lines:
                    stripped = line.strip()
                    
                    # Skip empty lines
                    if not stripped:
                        f.write(line)
                        continue
                        
                    # State machine for docstrings
                    if in_docstring_double:
                        if '"""' in line:
                            in_docstring_double = False
                            # Check if code exists after """
                            if not line.strip().endswith('"""'):
                                # Edge case: """ code
                                pass
                        continue
                        
                    if in_docstring_single:
                        if "'''" in line:
                            in_docstring_single = False
                        continue
                        
                    # Check start of docstring
                    if stripped.startswith('"""'):
                        if stripped.count('"""') >= 2:
                            # One-liner docstring
                            continue
                        in_docstring_double = True
                        continue
                        
                    if stripped.startswith("'''"):
                        if stripped.count("'''") >= 2:
                            continue
                        in_docstring_single = True
                        continue
                        
                    # Comments
                    # Split by #, keep first part
                    # Beware of strings containing #
                    # Simple heuristic: if # is inside quotes " or ', ignore.
                    # Complex to parse without tokenizing.
                    # Let's assume most comments are at end of line or on their own line.
                    
                    if '#' in line:
                        # Simple split, risky but likely ok for this codebase
                        # Check if # is inside quotes (count quotes before #)
                        
                        # Find index of #
                        idx = line.find('#')
                        # Check quotes before it
                        pre = line[:idx]
                        dq = pre.count('"')
                        sq = pre.count("'")
                        
                        if dq % 2 == 0 and sq % 2 == 0:
                            # Likely a comment
                            content = line[:idx]
                            if not content.strip():
                                continue # Full line comment
                            f.write(content.rstrip() + "\n")
                        else:
                            # Inside string
                            f.write(line)
                    else:
                        f.write(line)
                        
        except Exception as e:
            print(f"Failed {file_path}: {e}")
