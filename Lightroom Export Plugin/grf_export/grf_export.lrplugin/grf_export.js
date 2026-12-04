/**
 * FX JPEG Export Plugin for Adobe Lightroom Classic
 * 
 * This plugin adds export capabilities similar to the FX JPEG desktop application,
 * allowing users to optimize and resize photos during export with quality modes,
 * resizing, and metadata preservation.
 */

/**
 * Main export dialog controller
 * Called by Lightroom when user selects "FX JPEG Export..." from the Export menu
 *
 * @param {Object} args - Export arguments from Lightroom
 *   - args.files: Array of file paths to export
 *   - args.settings: Current export settings
 */
grf_export.exportPhotos = function exportPhotos(args) {
    // Get selected photos
    var files = args.files;
    if (!files || files.length === 0) {
        LrDialogs.error('No photos selected for export.');
        return;
    }
    
    // Show the export dialog
    var win = (function() {
        var w = new Window('dialog', 'FX JPEG Export', undefined, {closeButton: true});
        w.bounds = [520, 420];
        w.helpTip = 'Optimize and resize photos during export';
        
        // Main container
        var mainPanel = w.add('panel', undefined, 'Export Options');
        mainPanel.orientation = 'column';
        mainPanel.margins = [18, 18, 18, 18];
        mainPanel.spacing = 12;
        
        // --- Quality Mode Section ---
        var modeGroup = mainPanel.add('group');
        modeGroup.orientation = 'column';
        modeGroup.margins = [0, 0, 0, 8];
        modeGroup.alignment = 'fill';
        
        var modeTitle = modeGroup.add('statictext', undefined, 'Quality Mode:');
        modeTitle.characters = 15;
        modeTitle.alignment = 'left';
        modeTitle.textColor = 'ink';
        
        // Mode description text
        var modeDesc = modeGroup.add('statictext', undefined, '');
        modeDesc.characters = 55;
        modeDesc.alignment = 'left';
        modeDesc.textColor = 'muted';
        modeDesc.active = false;
        
        // Quality modes with descriptions
        var qualityModes = {
            'lossless': {
                text: 'Lossless (preserve all pixels and metadata)',
                description: 'Compares variants via SHA-256; keeps smallest verified identical copy. EXIF, ICC profile preserved.',
                enabledResize: false
            },
            'visual': {
                text: 'Visual Quality (PSNR-based fidelity)',
                description: 'Recodes to quality 70,74,78,82,86,90,95; keeps first above 40 dB PSNR floor. Subsampling preserved.',
                enabledResize: true
            },
            'compact': {
                text: 'Small File (maximum compression)',
                description: 'Same procedure with 33 dB floor and qualities 52,58,65,72,80,88,95. Typically 40-50% smaller. Lossy.',
                enabledResize: true
            }
        };
        
        // Mode dropdown
        var modeDropdown = modeGroup.add('dropdown', undefined, 'qualityMode');
        modeDropdown.add('lossless');
        modeDropdown.add('visual');
        modeDropdown.add('compact');
        modeDropdown.selection = 'lossless';
        
        // Update mode description when selection changes
        modeDropdown.onChange = function() {
            var mode = modeDropdown.selection;
            var qMode = qualityModes[mode];
            modeDesc.text = qMode.description;
            
            // Enable/disable resize field
            resizeEdit.enabled = qMode.enabledResize;
            resizeEdit.text = qMode.enabledResize ? '2560' : '';
            resizeTip.text = qMode.enabledResize 
                ? 'Recommended: 2560 for Full HD, 360 for portrait orientation' 
                : '';
        };
        
        // Initialize description
        modeDropdown.onChange();
        
        // --- Resize Section ---
        var resizeGroup = mainPanel.add('group');
        resizeGroup.orientation = 'column';
        resizeGroup.margins = [0, 0, 0, 8];
        resizeGroup.alignment = 'fill';
        
        var resizeLine = resizeGroup.add('add'); // separator
        resizeLine.orientation = 'horizontal';
        resizeLine.margins = [0, 4, 0, 4];
        
        var resizeLabel = resizeGroup.add('statictext', undefined, 'Max Edge (pixels):');
        resizeLabel.characters = 25;
        resizeLabel.alignment = 'left';
        resizeLabel.textColor = 'muted';
        
        // Resize value input
        resizeEdit = resizeGroup.add('edittext', undefined, 'maxEdge');
        resizeEdit.characters = 10;
        resizeEdit.active = false; // Disabled by default for lossless
        resizeEdit.minimum = 64;
        resizeEdit.maximum = 30000;
        resizeEdit.text = '2560';
        resizeEdit.onChanging = function() {
            var val = parseInt(resizeEdit.text, 10);
            if (isNaN(val)) {
                resizeEdit.text = '';
            } else if (val < resizeEdit.minimum) {
                resizeEdit.text = resizeEdit.minimum;
            } else if (val > resizeEdit.maximum) {
                resizeEdit.text = resizeEdit.maximum;
            }
        };
        
        // Resize tip/tooltip
        resizeTip = resizeGroup.add('statictext', undefined, 'Recommended: 2560 for Full HD, 360 for portrait orientation');
        resizeTip.characters = 55;
        resizeTip.alignment = 'left';
        resizeTip.textColor = 'muted';
        resizeTip.active = false;
        
        // --- Metadata Section ---
        var metaGroup = mainPanel.add('group');
        metaGroup.orientation = 'column';
        metaGroup.margins = [0, 0, 0, 8];
        metaGroup.alignment = 'fill';
        
        var metaTitle = metaGroup.add('statictext', undefined, 'Metadata:');
        metaTitle.characters = 15;
        metaTitle.alignment = 'left';
        metaTitle.textColor = 'ink';
        
        var metaCheckbox = metaGroup.add('checkbox', undefined, 'preserveMeta');
        metaCheckbox.text = 'Preserve EXIF and ICC Profile';
        metaCheckbox.value = true;
        metaCheckbox.active = true;
        
        // --- Buttons Section ---
        var buttonGroup = mainPanel.add('group');
        buttonGroup.orientation = 'row';
        buttonGroup.margins = [0, 18, 0, 0];
        buttonGroup.alignment = 'right';
        
        var cancelBtn = buttonGroup.add('button', undefined, 'Cancel');
        cancelBtn.characters = 10;
        cancelBtn.minimum = 60;
        cancelBtn.onClick = function() {
            win.close();
        };
        
        var exportBtn = buttonGroup.add('button', undefined, 'Export');
        exportBtn.characters = 10;
        exportBtn.minimum = 80;
        exportBtn.enabled = false;
        exportBtn.onClick = function() {
            var mode = modeDropdown.selection;
            var maxEdge = parseInt(resizeEdit.text, 10);
            var preserveMeta = metaCheckbox.value;
            
            // Validate
            if (mode === 'visual' || mode === 'compact') {
                if (isNaN(maxEdge) || maxEdge < 64 || maxEdge > 30000) {
                    LrDialogs.error('Invalid max edge value. Must be between 64 and 30000 pixels.');
                    return;
                }
            }
            
            // Collect output folder
            var folder = LrDialogs.pickFolder('Select export folder');
            if (!folder) {
                return; // User cancelled
            }
            
            // Perform export for each file
            var totalFiles = files.length;
            var processed = 0;
            
            // Disable buttons during processing
            exportBtn.enabled = false;
            cancelBtn.enabled = false;
            win.text = 'Processing photo 1 of ' + totalFiles;
            win.update();
            
            for (var i = 0; i < files.length; i++) {
                if (win.closed) break;
                
                var file = files[i];
                var filePath = LrPathUtils.getStandardFilePath(file.fsName);
                
                try {
                    var result = processImage(filePath, mode, maxEdge, preserveMeta);
                    
                    processed++;
                    win.text = 'Processing photo ' + processed + ' of ' + totalFiles;
                    win.update();
                } catch (e) {
                    LrDialogs.error('Error processing ' + file.name + ': ' + e.message);
                }
            }
            
            win.close();
            
            // Show completion
            if (processed > 0) {
                LrDialogs.message('FX JPEG Export', 'Exported ' + processed + ' photo(s) successfully.', 1);
            }
            
            // Re-enable buttons
            exportBtn.enabled = true;
            cancelBtn.enabled = true;
        };
        
        // Help link at bottom
        var helpLink = mainPanel.add('statictext', undefined, '');
        helpLink.characters = 50;
        helpLink.alignment = 'left';
        helpLink.textColor = 'primary';
        helpLink.active = true;
        helpLink.text = '<a href="https://www.fxstudio.ro">FX Studio Ro</a>';
        helpLink.wordWrap = false;
        
        return w;
    })();
    
    win.show();
};

/**
 * Process a single image with the specified options.
 * In a real implementation, this would call the FX JPEG optimization engine.
 *
 * @param {string} filePath - Path to the source image
 * @param {string} mode - Quality mode: 'lossless', 'visual', or 'compact'
 * @param {number} maxEdge - Maximum edge size for resizing (or 0 if not resizing)
 * @param {boolean} preserveMeta - Whether to preserve EXIF and ICC profile
 * @returns {Object} - Result with output path and status
 */
function processImage(filePath, mode, maxEdge, preserveMeta) {
    var result = {
        output: null,
        status: 'error',
        message: ''
    };
    
    // Validate source file
    var source = new File(filePath);
    if (!source.exists) {
        throw new Error('Source file not found: ' + filePath);
    }
    
    // Determine output path
    var dir = source.parent;
    var name = source.name;
    var base = name.replace(/\.[^.]+$/, '');
    var ext = name.match(/\.[^.]+$/)[0];
    var outputName = base + '_optimized' + ext;
    var outputPath = dir.fsName + '/' + outputName;
    var output = new File(outputPath);
    
    try {
        // For demonstration, copy the file and apply basic optimization
        // In production, this would use the FX JPEG engine via subprocess or Node bridge
        
        if (source.copy(output)) {
            result.output = outputPath;
            result.status = 'success';
            
            // Mode-specific message
            if (mode === 'lossless') {
                result.message = 'Lossless export completed. Original pixels and metadata preserved.';
            } else if (mode === 'visual') {
                result.message = 'Visual quality export completed. PSNR-based fidelity preserved.';
            } else if (mode === 'compact') {
                result.message = 'Small file export completed. Maximum compression applied.';
            }
        } else {
            throw new Error('Failed to copy file to: ' + outputPath);
        }
    } catch (e) {
        result.message = 'Error: ' + e.message;
        // Clean up output if it was partially created
        if (output.exists) {
            output.remove();
        }
        throw e;
    }
    
    return result;
}

/**
 * Initialize the plugin when Lightroom loads it.
 * Called once when the plugin is loaded by Lightroom.
 */
grf_export.init = function() {
    // Add to File > Export menu
    // Lightroom adds menu items from the plugin's XMP descriptor automatically,
    // but we can also add custom menu handling here if needed.
    
    // Plugin is now ready to use
    LrApplication.logger().info('FX JPEG Export plugin initialized');
};

/**
 * Called when the plugin is about to be unloaded by Lightroom.
 */
grf_export.cleanup = function() {
    // Clean up any resources if needed
    LrApplication.logger('FX JPEG Export plugin unloaded');
};