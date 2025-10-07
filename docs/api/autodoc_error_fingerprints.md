# Error Fingerprints API (Auto-generated)

This page contains the automatically generated API documentation for the error detection system.

## Module: error_fingerprints

```{eval-rst}
.. automodule:: error_fingerprints
   :members:
   :undoc-members:
   :show-inheritance:
```

## ErrorScanner Base Class

```{eval-rst}
.. autoclass:: error_fingerprints.ErrorScanner
   :members:
   :undoc-members:
   :show-inheritance:
   :special-members: __init__
```

## Data Structures

### ErrorMatch

```{eval-rst}
.. autoclass:: error_fingerprints.ErrorMatch
   :members:
   :undoc-members:
   :show-inheritance:
```

### ErrorPattern

```{eval-rst}
.. autoclass:: error_fingerprints.ErrorPattern
   :members:
   :undoc-members:
   :show-inheritance:
```

## Enumerations

### ErrorSeverity

```{eval-rst}
.. autoclass:: error_fingerprints.ErrorSeverity
   :members:
   :undoc-members:
```

### ErrorCategory

```{eval-rst}
.. autoclass:: error_fingerprints.ErrorCategory
   :members:
   :undoc-members:
```

## Built-in Scanners

### LogFileErrorScanner

```{eval-rst}
.. autoclass:: error_fingerprints.LogFileErrorScanner
   :members:
   :undoc-members:
   :show-inheritance:
```

### StderrErrorScanner

```{eval-rst}
.. autoclass:: error_fingerprints.StderrErrorScanner
   :members:
   :undoc-members:
   :show-inheritance:
```

### ModelLogErrorScanner

```{eval-rst}
.. autoclass:: error_fingerprints.ModelLogErrorScanner
   :members:
   :undoc-members:
   :show-inheritance:
```

## Utility Functions

```{eval-rst}
.. autofunction:: error_fingerprints.scan_for_errors
.. autofunction:: error_fingerprints.register_custom_scanner
.. autofunction:: error_fingerprints.get_registered_scanners
```
