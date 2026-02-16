import React, { useState } from 'react';
import Layout from '@/components/Layout';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Upload, CheckCircle, AlertCircle } from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';
import { useAuth } from '@/contexts/AuthContext';
import { useNavigate } from 'react-router-dom';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const KYC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    document_type: 'passport',
    document_number: '',
    document_front: null,
    document_back: null,
    selfie: null,
    address: '',
    city: '',
    country: '',
    postal_code: ''
  });
  const [previews, setPreviews] = useState({
    document_front: null,
    document_back: null,
    selfie: null
  });
  const [loading, setLoading] = useState(false);

  const handleFileChange = (field, file) => {
    if (file) {
      setFormData({...formData, [field]: file});
      const reader = new FileReader();
      reader.onloadend = () => {
        setPreviews({...previews, [field]: reader.result});
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSubmit = async () => {
    setLoading(true);
    try {
      // En producción, subir imágenes a storage (S3, etc.)
      // Por ahora simular URLs
      const kycData = {
        document_type: formData.document_type,
        document_number: formData.document_number,
        document_front_url: 'https://example.com/doc_front.jpg',
        document_back_url: formData.document_back ? 'https://example.com/doc_back.jpg' : null,
        selfie_url: 'https://example.com/selfie.jpg',
        address: formData.address,
        city: formData.city,
        country: formData.country,
        postal_code: formData.postal_code
      };

      await axios.post(`${API}/kyc/submit`, kycData, { withCredentials: true });
      toast.success('KYC submitted successfully! Verification in progress.');
      navigate('/dashboard');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'KYC submission failed');
    } finally {
      setLoading(false);
    }
  };

  if (user?.kyc_status === 'verified') {
    return (
      <Layout>
        <div className="max-w-2xl mx-auto" data-testid="kyc-verified">
          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <div className="flex items-center gap-3">
                <CheckCircle className="text-positive" size={32} />
                <div>
                  <CardTitle className="text-white">KYC Verified</CardTitle>
                  <CardDescription>Your identity has been verified successfully</CardDescription>
                </div>
              </div>
            </CardHeader>
          </Card>
        </div>
      </Layout>
    );
  }

  if (user?.kyc_status === 'pending') {
    return (
      <Layout>
        <div className="max-w-2xl mx-auto" data-testid="kyc-pending">
          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <div className="flex items-center gap-3">
                <AlertCircle className="text-[#FFD600]" size={32} />
                <div>
                  <CardTitle className="text-white">KYC Under Review</CardTitle>
                  <CardDescription>Your documents are being verified. This usually takes 24-48 hours.</CardDescription>
                </div>
              </div>
            </CardHeader>
          </Card>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="max-w-4xl mx-auto" data-testid="kyc-form">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-white tracking-tight">KYC Verification</h1>
          <p className="text-[#A1A1AA] mt-1">Complete your identity verification to unlock all features</p>
        </div>

        {/* Progress Steps */}
        <div className="flex items-center justify-between mb-8">
          {[1, 2, 3].map((s) => (
            <div key={s} className="flex items-center flex-1">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center font-bold ${
                step >= s ? 'bg-[#00D4FF] text-black' : 'bg-[#1E1E1E] text-[#52525B]'
              }`}>
                {s}
              </div>
              {s < 3 && <div className={`flex-1 h-1 mx-2 ${
                step > s ? 'bg-[#00D4FF]' : 'bg-[#1E1E1E]'
              }`} />}
            </div>
          ))}
        </div>

        {/* Step 1: Document Information */}
        {step === 1 && (
          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <CardTitle className="text-white">Document Information</CardTitle>
              <CardDescription>Provide your identification document details</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label>Document Type</Label>
                <Select value={formData.document_type} onValueChange={(v) => setFormData({...formData, document_type: v})}>
                  <SelectTrigger data-testid="document-type-select">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="passport">Passport</SelectItem>
                    <SelectItem value="id_card">National ID Card</SelectItem>
                    <SelectItem value="drivers_license">Driver's License</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label>Document Number</Label>
                <Input
                  value={formData.document_number}
                  onChange={(e) => setFormData({...formData, document_number: e.target.value})}
                  placeholder="Enter document number"
                  data-testid="document-number-input"
                />
              </div>

              <div>
                <Label>Country of Issue</Label>
                <Input
                  value={formData.country}
                  onChange={(e) => setFormData({...formData, country: e.target.value})}
                  placeholder="Country"
                  data-testid="country-input"
                />
              </div>

              <Button
                onClick={() => setStep(2)}
                disabled={!formData.document_number || !formData.country}
                className="w-full bg-[#00D4FF] text-black"
                data-testid="next-step-1"
              >
                Next Step
              </Button>
            </CardContent>
          </Card>
        )}

        {/* Step 2: Document Upload */}
        {step === 2 && (
          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <CardTitle className="text-white">Upload Documents</CardTitle>
              <CardDescription>Upload clear photos of your identification document</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              {/* Front */}
              <div>
                <Label>Document Front</Label>
                <div className="mt-2 border-2 border-dashed border-[#27272A] rounded-sm p-6 text-center hover:border-[#00D4FF] transition-colors">
                  {previews.document_front ? (
                    <img src={previews.document_front} alt="Document Front" className="max-h-48 mx-auto rounded" />
                  ) : (
                    <div>
                      <Upload className="mx-auto text-[#A1A1AA] mb-2" size={40} />
                      <p className="text-[#A1A1AA] text-sm">Click to upload or drag and drop</p>
                    </div>
                  )}
                  <input
                    type="file"
                    accept="image/*"
                    onChange={(e) => handleFileChange('document_front', e.target.files[0])}
                    className="hidden"
                    id="doc-front"
                    data-testid="upload-doc-front"
                  />
                  <label htmlFor="doc-front" className="cursor-pointer block mt-2">
                    <Button type="button" variant="outline" className="w-full">
                      {previews.document_front ? 'Change' : 'Upload'}
                    </Button>
                  </label>
                </div>
              </div>

              {/* Back */}
              {formData.document_type !== 'passport' && (
                <div>
                  <Label>Document Back</Label>
                  <div className="mt-2 border-2 border-dashed border-[#27272A] rounded-sm p-6 text-center hover:border-[#00D4FF] transition-colors">
                    {previews.document_back ? (
                      <img src={previews.document_back} alt="Document Back" className="max-h-48 mx-auto rounded" />
                    ) : (
                      <div>
                        <Upload className="mx-auto text-[#A1A1AA] mb-2" size={40} />
                        <p className="text-[#A1A1AA] text-sm">Click to upload or drag and drop</p>
                      </div>
                    )}
                    <input
                      type="file"
                      accept="image/*"
                      onChange={(e) => handleFileChange('document_back', e.target.files[0])}
                      className="hidden"
                      id="doc-back"
                    />
                    <label htmlFor="doc-back" className="cursor-pointer block mt-2">
                      <Button type="button" variant="outline" className="w-full">
                        {previews.document_back ? 'Change' : 'Upload'}
                      </Button>
                    </label>
                  </div>
                </div>
              )}

              <div className="flex gap-3">
                <Button onClick={() => setStep(1)} variant="outline" className="flex-1">
                  Back
                </Button>
                <Button
                  onClick={() => setStep(3)}
                  disabled={!formData.document_front || (formData.document_type !== 'passport' && !formData.document_back)}
                  className="flex-1 bg-[#00D4FF] text-black"
                  data-testid="next-step-2"
                >
                  Next Step
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Step 3: Selfie & Address */}
        {step === 3 && (
          <Card className="bg-[#121212] border-[#27272A]">
            <CardHeader>
              <CardTitle className="text-white">Selfie & Address Verification</CardTitle>
              <CardDescription>Take a selfie and provide your residential address</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div>
                <Label>Selfie with Document</Label>
                <div className="mt-2 border-2 border-dashed border-[#27272A] rounded-sm p-6 text-center hover:border-[#00D4FF] transition-colors">
                  {previews.selfie ? (
                    <img src={previews.selfie} alt="Selfie" className="max-h-48 mx-auto rounded" />
                  ) : (
                    <div>
                      <Upload className="mx-auto text-[#A1A1AA] mb-2" size={40} />
                      <p className="text-[#A1A1AA] text-sm">Upload a selfie holding your document</p>
                    </div>
                  )}
                  <input
                    type="file"
                    accept="image/*"
                    onChange={(e) => handleFileChange('selfie', e.target.files[0])}
                    className="hidden"
                    id="selfie"
                    data-testid="upload-selfie"
                  />
                  <label htmlFor="selfie" className="cursor-pointer block mt-2">
                    <Button type="button" variant="outline" className="w-full">
                      {previews.selfie ? 'Change' : 'Upload'}
                    </Button>
                  </label>
                </div>
              </div>

              <div>
                <Label>Address</Label>
                <Input
                  value={formData.address}
                  onChange={(e) => setFormData({...formData, address: e.target.value})}
                  placeholder="Street address"
                  data-testid="address-input"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label>City</Label>
                  <Input
                    value={formData.city}
                    onChange={(e) => setFormData({...formData, city: e.target.value})}
                    placeholder="City"
                  />
                </div>
                <div>
                  <Label>Postal Code</Label>
                  <Input
                    value={formData.postal_code}
                    onChange={(e) => setFormData({...formData, postal_code: e.target.value})}
                    placeholder="Postal code"
                  />
                </div>
              </div>

              <div className="flex gap-3">
                <Button onClick={() => setStep(2)} variant="outline" className="flex-1">
                  Back
                </Button>
                <Button
                  onClick={handleSubmit}
                  disabled={loading || !formData.selfie || !formData.address || !formData.city}
                  className="flex-1 bg-[#00D4FF] text-black"
                  data-testid="submit-kyc"
                >
                  {loading ? 'Submitting...' : 'Submit KYC'}
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </Layout>
  );
};

export default KYC;